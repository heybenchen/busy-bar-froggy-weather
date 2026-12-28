// What the front display shows: the frog on the left 34 columns, the day beside it; or the day by the hour; or three days side by side.
import { chart, CHART_H, CHART_W, QUARTER } from "./chart.ts";
import { OVER, type El } from "./device.ts";
import ACTS from "./scenes.json";
import type { Part } from "./slides.ts";
import { chanceShown, type Day, type Hours, type Kind, type Now } from "./weather.ts";

const WHITE = "#FFFFFFFF";
const HIGH = "#FFC861FF";
const LOW = "#7DB8FFFF";
const WET = "#8FD2FFFF";
const GRAY = "#A8B0BCFF";

/** Every scene the app has, for the parade: all but the one without a forecast. */
export const SCENES = Object.keys(ACTS).filter((name) => name !== "lost");

/** Where the clothes are the same or hidden, some steps of temperature share a scene: here is which. */
const SHARED: Record<string, number[]> = {
  partly: [0, 1, 2, 3, 4, 5, 5, 5],
  cloudy: [0, 1, 2, 3, 4, 4, 6, 7],
  wind: [0, 1, 2, 3, 4, 5, 6, 6],
  snow: [0, 1, 2, 2, 2, 2, 2, 2],
  rain: [3, 3, 3, 3, 5, 5, 6, 6],
  storm: [0, 1, 3, 3, 4, 6, 6, 6],
  fog: [1, 1, 3, 3, 3, 6, 6, 6],
  night: [1, 1, 3, 3, 5, 5, 6, 6],
};

/** The scene for a day: its weather, the step of temperature, and whether it is dark out. */
export function sceneOf({ kind, step, bright, fall }: Pick<Day, "kind" | "step" | "bright" | "fall">, daylight: boolean): string {
  if (kind === "sunny") {
    if (!daylight) return `night${SHARED["night"]![step]}`;
    return step <= 1 ? `cold${step}` : step === 7 ? "hot7" : step >= 5 ? "sunny5" : `sunny${step}${bright ? "s" : ""}`;
  }
  if (kind === "storm" && fall === "storm" && step <= 1) step = 3; // rain after all
  if (kind === "partly" && step === 7 && daylight) return "hot7";
  return `${kind}${SHARED[kind]![step]}${daylight ? "" : "_n"}`;
}

/** For the parade: a day that goes with a scene. */
export function dayOf(scene: string): { day: Day; daylight: boolean } {
  const [, place, digit, sign] = /^([a-z]+)(\d)(.*)$/.exec(scene)!;
  const step = Number(digit);
  const kind = (place === "cold" || place === "hot" || place === "night" ? "sunny" : place) as Kind;
  const wet = kind === "rain" || kind === "storm" || kind === "snow";
  const high = [-9, 0, 6, 12, 17, 22, 27, 33][step]!;
  return {
    day: {
      kind, step, high, low: high - 7, bright: sign === "s", chance: wet ? 80 : 0, weekday: "",
      sky: wet || kind === "wind" ? "cloudy" : kind, fall: kind === "storm" && step <= 1 ? "snow" : wet ? kind : "rain",
    },
    daylight: place !== "night" && sign !== "_n",
  };
}

/** The reactions in each scene's file: act0 is a stroke on the head, the others belong to the weather and the clothes. */
export const actsOf = (scene: string): number => (ACTS as Record<string, number>)[scene] ?? 0;

const text = (id: string, t: string, font: string, color: string, x: number, y: number, align = "top_left"): El => ({ id, type: "text", text: t, font, color, x, y, align, z_index: 2 });
const loop = (id: string, name: string, x: number, y: number): El => ({ id, type: "animation", path: `animations/${name}.anim`, section: "idle", loop: true, x, y, z_index: 1 });

/** The frog's own loop. It lets a reaction that is playing finish. */
export const frog = (scene: string): El => ({ id: "frog", type: "animation", path: `animations/${scene}.anim`, section: "idle", loop: true, await_previous_end: true, x: 0, y: 0, z_index: 5 });
/** A reaction, once. It reaches over the numbers, so the frog lies above them. */
export const act = (scene: string, n: number): El => ({ ...frog(scene), section: `act${n}`, loop: false, await_previous_end: false });
/** Across the forecast, one way or the other. */
export const hop = (way: "left" | "right"): El => ({ id: `hop-${way}`, type: "animation", path: "animations/hop.anim", section: way, loop: false, x: 0, y: 0, z_index: OVER + 5 });

/** What is on the display when nothing moves, and the same as parts that can slide. */
export type View = { els: El[]; parts: Part[] };

/** The widths of numbers in the bar's largest, large and small fonts, the gap after each digit included. */
function bigW(t: string): number {
  const digit = t.length <= 2 ? 8 : 7;
  let w = 0;
  for (const c of t) w += c === "1" ? 5 : c === "-" ? 4 : digit;
  return w;
}
export function smallW(t: string): number {
  let w = 0;
  for (const c of t) w += c === "%" ? 5 : c === "1" || c === "-" ? 3 : 4;
  return w;
}

/** Within the numbers that tools/slides.py has made slides for. */
const show = (celsius: number, fahrenheit: boolean) => String(Math.max(-80, Math.min(130, Math.round(fahrenheit ? celsius * 1.8 + 32 : celsius))) || 0);

/** A number in the small font, as text and as a part. */
function small(view: View, id: string, part: string, t: string, color: string, x: number, y: number): void {
  view.els.push(text(id, t, "small", color, x, y));
  view.parts.push({ name: part, section: t, x, y: y + 2 });
}

const X = 37;

/**
 * Beside the frog: the temperature now, large; under it the day's high and low, unless `range` is off. On the right the
 * sky as it is now, or what is going to fall, with its chance.
 */
export function homeScreen(d: Day, now: Now, scene: string, daylight: boolean, fahrenheit: boolean, range: boolean): View {
  const view: View = { els: [frog(scene)], parts: [{ name: `${scene}_go`, section: "", x: 0, y: 0 }] };
  const { els, parts } = view;
  const high = show(d.high, fahrenheit), low = show(d.low, fahrenheit);
  const t = now.temp === null ? high : show(now.temp, fahrenheit);
  // On its own it stands in the middle. Three characters take a lighter font.
  const top = range ? 0 : 3;
  const degree = X + bigW(t);
  els.push(text("now", t, t.length <= 2 ? "extra_large" : "large", WHITE, X, top - 2));
  els.push({ id: "deg", type: "image", path: "images/deg.png", x: degree, y: top, z_index: 2 });
  parts.push({ name: "now", section: t, x: X, y: top });

  let end = degree + 2;
  let lowEnd = X - 1;
  if (range) {
    const lowX = X + smallW(high) + 2;
    lowEnd = lowX + smallW(low) - 1;
    end = Math.max(end, lowEnd);
    small(view, "high", "hi", high, HIGH, X, 9);
    small(view, "low", "lo", low, LOW, lowX, 9);
  }

  const falling = now.kind === "rain" || now.kind === "snow" || now.kind === "storm" ? now.kind : null;
  let icon: string, x: number;
  if (falling || d.kind === "rain" || d.kind === "storm" || d.kind === "snow" || chanceShown(d)) {
    const fall = falling ?? d.fall;
    icon = fall === "snow" ? "p_flake" : fall === "storm" ? "p_bolt" : "p_drop";
    // A dark column between it and the degree sign of three characters.
    x = degree >= 55 ? 59 : 58;
    if (chanceShown(d)) {
      // The drop above it says what it is: where three numbers are too many, the sign can go.
      const sign = lowEnd + 3 <= 72 - smallW(`${d.chance}%`) + 1;
      const chance = sign ? `${d.chance}%` : String(d.chance);
      small(view, "chance", "wet", chance, WET, 73 - smallW(chance), 9);
    }
  } else {
    const wide = end <= 55;
    const sky = d.kind === "wind" ? "wind" : now.kind === "sunny" ? (daylight ? "sun" : "moon") : now.kind === "partly" ? (daylight ? "partly" : "npartly") : now.kind;
    // The large picture needs the whole height beside the numbers; when they are long, a small one stays above them.
    icon = wide ? `i_${sky}` : sky === "moon" ? "s_moon" : sky === "npartly" ? "s_npartly" : `s_${sky}`;
    x = wide ? 56 : 61;
  }
  els.push(loop("icon", icon, x, 0));
  parts.push({ name: "sky", section: icon, x, y: 0 });
  return view;
}

/** One day of the forecast is this wide: three are in view. */
const DAY_W = 24;
export const PAGE = 3;

/** Three days side by side, from day `from` on. Today's name is white. */
export function daysScreen(days: Day[], from: number, fahrenheit: boolean): View {
  const view: View = { els: [], parts: [] };
  days.slice(from, from + PAGE).forEach((d, i) => {
    const today = from + i === 0;
    const x = i * DAY_W + 1;
    const icon = d.kind === "sunny" ? "sun" : d.kind === "storm" && d.fall === "snow" ? "snow" : d.kind;
    view.els.push(text(`day${i}`, d.weekday, "tiny", today ? WHITE : GRAY, x, 0), loop(`pic${i}`, `s_${icon}`, x, 6));
    view.parts.push({ name: "day", section: `${icon}${d.weekday}${today ? "1" : ""}`, x, y: 1 });
    // "102" keeps its distance from the next day.
    const at = (t: string) => x + (t.length > 2 && t[0] !== "-" ? 11 : 12);
    const high = show(d.high, fahrenheit), low = show(d.low, fahrenheit);
    small(view, `hi${i}`, "hi", high, HIGH, at(high), -1);
    small(view, `lo${i}`, "lo", low, LOW, at(low), 8);
  });
  return view;
}

const CHART_X = 72 - CHART_W;

export function hourlyScreen(h: Hours, fahrenheit: boolean): View {
  const view: View = { els: [], parts: [] };
  small(view, "top", "hi", show(h.high, fahrenheit), HIGH, 1, -1);
  small(view, "bottom", "lo", show(h.low, fahrenheit), LOW, 1, 8);
  // The chart is drawn anew every day, so it can't slide: a black curtain that can opens and closes over it.
  view.els.push({ id: "chart", type: "xpmbitmap", data: chart(h), x: CHART_X, y: 0, z_index: OVER + 1 });
  (fahrenheit ? ["6A", "12", "6P"] : ["6", "12", "18"]).forEach((t, i) =>
    view.els.push(text(`clock${i}`, t, "tiny", GRAY, CHART_X + QUARTER * (i + 1), CHART_H, "top_mid")),
  );
  view.parts.push({ name: "clock", section: fahrenheit ? "f" : "c", x: CHART_X, y: CHART_H + 1 });
  return view;
}
export const curtain = (section: "open" | "u" | "d"): El => ({ id: "curtain", type: "animation", path: "animations/curtain.anim", section, loop: false, x: CHART_X, y: 0, z_index: OVER + 2 });

/** Before the first forecast: the tadpole, and dashes where the numbers will stand. */
export const loadingScreen = (): El[] => [frog("load"), text("now", "--", "bold", WHITE, X, -1), text("high", "--", "small", HIGH, X, 8), text("low", "--", "small", LOW, X + 8, 8)];

export const lostScreen = (first: string, second: string): El[] => [frog("lost"), text("high", first, "small", WHITE, X, 0), text("low", second, "small", GRAY, X, 7)];
