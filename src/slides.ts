// The movements from view to view. The bar plays them by itself, from files made for it by tools/slides.py: an app that
// moves things on its own gets a few pictures a second at best.
import { OVER, type El } from "./device.ts";

/** One day of the forecast is this wide: a page of three is in view. */
export const DAY_W = 24;
export const PAGE = 3;

/** Something that can slide: which file, which of its sections, and where it stands when it has arrived. */
export type Part = { name: string; section: string; x: number; y: number };

/** Up or down. */
export type Way = "u" | "d";

const FPS = 40;
const ROWS = 13;
/** The chart comes last: a wait until the numbers stand, then it is drawn. */
const CHART = 40;
/** A page of the days: 18 steps, 30 a second. */
export const PAGE_MS = 600;
/** So many numbers share a file. */
const SHARE = 50;
export const slideMs = (chart: boolean) => (chart ? CHART : ROWS) * (1000 / FPS);

/** Hides the view that is left, while its parts slide out above. */
export const BACKDROP: El = { id: "backdrop", type: "rectangle", x: 0, y: 0, width: 72, height: 16, fill: "solid", fill_colors: ["#000000FF"], border_width: 0, z_index: OVER };

const STEP: Record<Way, number> = { u: -16, d: 16 };

/** Everything that moves, and what lies between: `over` is the chart with its curtain. */
export function slide(out: Part[], into: Part[], way: Way, over: El[]): El[] {
  const els = [BACKDROP, ...over];
  const add = ({ name, section, x, y }: Part, leaving: boolean) => {
    const frog = name.endsWith("_go");
    // Each file holds the way in. The way out is the same, one step further on. Only the frog has files for both.
    const dy = leaving && !frog ? STEP[way] : 0;
    els.push({
      id: `s${els.length}`, type: "animation", path: `animations/${frog ? name : `${way}_${name}`}.anim`, section: frog ? way : section, loop: false,
      x, y: y + dy - (way === "d" && !frog ? 16 : 0), z_index: OVER + (frog ? 3 : 4),
    });
  };
  for (const p of out) add(p, true);
  for (const p of into) add(p, false);
  return els;
}

/** Left and right, through the days. */
export type Side = "l" | "r";

/**
 * Two pages of days, `left` beside `right`, as they scroll past. Every day has files of its own place, for both ways: where
 * one way ends, the other can begin. To open a file takes the bar a good while, so these are opened long before the wheel
 * turns, and stay open. A file that has come to its end can't start again, so it has to `rest` in time: that changes
 * nothing in the picture, but keeps it going.
 */
export function across(left: Part[], right: Part[], side: Side, rest: boolean): El[] {
  const els: El[] = [];
  [left, right].forEach((page, p) =>
    page.forEach(({ name, section, x, y }, i) => {
      const day = Math.floor(i / 3);
      // On the first page a file reaches from the edge of the display. "102" stands one column to the left.
      const home = day * DAY_W + (name === "day" ? 1 : 13);
      const share = name === "day" ? "" : Math.floor((Number(section) + 100) / SHARE);
      els.push({
        id: `w${els.length}`, type: "animation", path: `animations/p${p * PAGE + day}_${name}${share}.anim`,
        section: rest ? "rest" : side + section, loop: rest, await_previous_end: rest,
        x: p === 0 ? x - home : x, y, z_index: OVER + 4,
      });
    }),
  );
  return els;
}
