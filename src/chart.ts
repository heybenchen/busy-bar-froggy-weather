// The day by the hour, midnight to midnight: the temperature as a line, and behind it the chance of rain or snow.
//
//   ┌────────────────────────┐
//   │ 72     ▂▄▆▆▄▂ ·····    │
//   │ 54 ▄▂▂▄▆███▆▄▂    ▂    │
//   │      6A   12   6P      │
//   └────────────────────────┘
import type { Hours } from "./weather.ts";

/** Six hours take 14 columns. */
export const CHART_W = 56;
export const CHART_H = 11;
export const QUARTER = CHART_W / 4;

/** A day that hardly changes is drawn as the nearly flat line that it is. In degrees Celsius. */
const MIN_SPAN = 4;

/** Less than this, in percent, is as good as none. */
const SOME = 10;

type Rgb = [number, number, number];

/** The line takes the colours of the day's high and low, from the top row to the bottom one. */
const WARM: Rgb = [255, 200, 97];
const COOL: Rgb = [125, 184, 255];
const RAIN: Rgb = [18, 58, 122];
const RAIN_TOP: Rgb = [36, 100, 190];
const SNOW: Rgb = [74, 82, 104];
const SNOW_TOP: Rgb = [122, 134, 160];
const NOW: Rgb = [255, 255, 255];
const NOW_LINE: Rgb = [96, 100, 110];
/** What is over is darker. */
const PAST = 0.5;

const hex = (rgb: Rgb, k = 1) => `#${rgb.map((v) => Math.round(v * k).toString(16).padStart(2, "0")).join("").toUpperCase()}`;
const mix = (a: Rgb, b: Rgb, t: number): Rgb => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

/** A letter for each row of the line, and a small one for the hours that are over. */
const BRIGHT = "ABCDEFGHIJK";
const DARK = "abcdefghijk";
const PALETTE = (() => {
  const out = [". c None"];
  // Two rows share a colour: a picture can have 32 at most.
  for (let row = 0; row < CHART_H; row += 2) {
    const c = mix(WARM, COOL, row / (CHART_H - 1));
    out.push(`${BRIGHT[row]} c ${hex(c)}`, `${DARK[row]} c ${hex(c, PAST)}`);
  }
  for (const [name, c] of [["R", RAIN], ["T", RAIN_TOP], ["S", SNOW], ["U", SNOW_TOP]] as [string, Rgb][]) {
    out.push(`${name} c ${hex(c)}`, `${name.toLowerCase()} c ${hex(c, PAST)}`);
  }
  out.push(`N c ${hex(NOW)}`, `| c ${hex(NOW_LINE)}`);
  return out;
})();

/** The row of each column's temperature, null where the forecast has none. */
export function rowsOf(temps: (number | null)[]): (number | null)[] {
  const known = temps.filter((t): t is number => t !== null);
  if (known.length === 0) return Array.from({ length: CHART_W }, () => null);
  let top = Math.max(...known), bottom = Math.min(...known);
  const slack = (MIN_SPAN - (top - bottom)) / 2;
  if (slack > 0) {
    top += slack;
    bottom -= slack;
  }
  return Array.from({ length: CHART_W }, (_, x) => {
    const hour = ((x + 0.5) * 24) / CHART_W;
    const a = temps[Math.floor(hour)] ?? null;
    if (a === null) return null;
    const b = temps[Math.floor(hour) + 1] ?? a;
    const t = a + (b - a) * (hour % 1);
    return Math.round(((top - t) / (top - bottom)) * (CHART_H - 1));
  });
}

/** The column of the present moment. */
export const nowColumn = (hour: number) => Math.min(CHART_W - 1, Math.floor((hour * CHART_W) / 24));

/** The chart as an XPM2 picture. */
export function chart({ temps, chances, snows, hour }: Hours): string {
  const rows = rowsOf(temps);
  const now = nowColumn(hour);
  const grid: string[][] = Array.from({ length: CHART_H }, () => Array<string>(CHART_W).fill("."));
  for (let x = 0; x < CHART_W; x++) {
    const past = x < now;
    const slot = Math.floor(((x + 0.5) * 24) / CHART_W);
    const chance = chances[slot] ?? 0;
    const height = chance < SOME ? 0 : Math.round((chance / 100) * CHART_H);
    const [fill, edge] = snows[slot] ? ["S", "U"] : ["R", "T"];
    for (let y = CHART_H - height; y < CHART_H; y++) {
      const c = y === CHART_H - height ? edge! : fill!;
      grid[y]![x] = past ? c.toLowerCase() : c;
    }
    if (x === now) for (let y = 0; y < CHART_H; y++) grid[y]![x] = "|";
    const row = rows[x] ?? null;
    if (row === null) continue;
    // Where it is steep, the line fills the rows up to the column before.
    const before = rows[x - 1] ?? row;
    const from = before < row ? before + 1 : row, to = before > row ? before - 1 : row;
    for (let y = from; y <= to; y++) grid[y]![x] = (past ? DARK : BRIGHT)[y - (y % 2)]!;
    if (x === now) grid[row]![x] = "N";
  }
  return ["! XPM2", `${CHART_W} ${CHART_H} ${PALETTE.length} 1`, ...PALETTE, ...grid.map((r) => r.join(""))].join("\n");
}
