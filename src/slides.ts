// The movements from view to view. The bar plays them by itself, from files made for it by tools/slides.py: an app that
// moves things on its own gets a few pictures a second at best.
import { OVER, type El } from "./device.ts";

/** Something that can slide: which file, which of its sections, and where it stands when it has arrived. */
export type Part = { name: string; section: string; x: number; y: number };

/** Up, down, left, right. */
export type Way = "u" | "d" | "l" | "r";

const FPS = 40;
const ROWS = 13;
const COLUMNS = 24;
/** The chart comes last: a wait until the numbers stand, then it is drawn. */
const CHART = 40;
export const slideMs = (way: Way, chart: boolean) => (chart ? CHART : way === "u" || way === "d" ? ROWS : COLUMNS) * (1000 / FPS);

/** Hides the view that is left, while its parts slide out above. */
const BACKDROP: El = { id: "backdrop", type: "rectangle", x: 0, y: 0, width: 72, height: 16, fill: "solid", fill_colors: ["#000000FF"], border_width: 0, z_index: OVER };

const STEP: Record<Way, [number, number]> = { u: [0, -16], d: [0, 16], l: [-72, 0], r: [72, 0] };

/** Everything that moves, and what lies between: `over` is the chart with its curtain. */
export function slide(out: Part[], into: Part[], way: Way, over: El[]): El[] {
  const els = [BACKDROP, ...over];
  const add = ({ name, section, x, y }: Part, leaving: boolean) => {
    const frog = name.endsWith("_go");
    // Each file holds the way in. The way out is the same, one step further on. Only the frog has files for both.
    const [dx, dy] = leaving && !frog ? STEP[way] : [0, 0];
    els.push({
      id: `s${els.length}`, type: "animation", path: `animations/${frog ? name : `${way}_${name}`}.anim`, section: frog ? way : section, loop: false,
      x: x + dx - (way === "r" ? 72 : 0), y: y + dy - (way === "d" && !frog ? 16 : 0), z_index: OVER + (frog ? 3 : 4),
    });
  };
  for (const p of out) add(p, true);
  for (const p of into) add(p, false);
  return els;
}
