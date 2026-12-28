import manifest from "./appmeta/manifest.json";

export const APP = manifest.id;
const BASE = `http://${__BUSY_ADDR__}/api`;

export type El = { id: string; type: string; x: number; y: number; [key: string]: unknown };

/** Into the bar's log. */
export function report(err: unknown): void {
  console.error(APP, err instanceof Error ? err.message : err);
}

async function send(method: string, body: Record<string, unknown>): Promise<void> {
  const res = await fetch(`${BASE}/display/draw`, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ application_name: APP, ...body }),
  });
  if (!res.ok) throw new Error(`${method} draw: HTTP ${res.status}`);
}

const post = (elements: El[]) => send("POST", { priority: 50, elements });

/** What the bar shows now, by element id, so that only changes are sent. */
let shown: Record<string, El> = {};
type Movement = { from: El[]; ms: number };
type Frame = { els: El[]; first: El | null; play: Movement | null };
let next: Frame | null = null;
let pumping: Promise<void> | null = null;
let retry: ReturnType<typeof setTimeout> | undefined;
let closed = false;

const same = (a: El | undefined, b: El) => a !== undefined && (a === b || JSON.stringify(a) === JSON.stringify(b));
/** Out of sight: what is gone leaves the display in the same request that brings the new, so nothing blinks. Then it is removed. */
const away = (e: El): El => ({ ...e, y: -200 });

/** From here up elements lie over everything else: they belong to a movement between two views. */
export const OVER = 50;

function push(frame: Frame): Promise<void> {
  if (closed) return Promise.resolve();
  next = frame;
  pumping ??= pump().finally(() => {
    pumping = null;
  });
  return pumping;
}

/**
 * Shows exactly these elements. One request at a time; frames that arrive meanwhile replace each other. `first` is
 * sent on its own just before: a reaction that plays once, under the id of the loop that takes over from it.
 */
export function show(els: El[], first: El | null = null): Promise<void> {
  // A plain repaint does not swallow a reaction that is still waiting to be sent.
  return push({ els, first: first ?? next?.first ?? null, play: null });
}

/**
 * Starts a movement of `ms`, all of it with one request: elements that lie `OVER` what is shown, which stays as it is.
 * The next `show` takes them away. `from` is the view that is left.
 */
export const play = (els: El[], from: El[], ms: number): Promise<void> => push({ els, first: null, play: { from, ms } });
/** When the last movement began. */
let playedAt = 0;

/** Exactly these elements, with one request; then what is gone is removed. */
async function replace(els: El[]): Promise<void> {
  const now: Record<string, El> = {};
  for (const e of els) now[e.id] = e;
  const changed = els.filter((e) => !same(shown[e.id], e));
  const gone = Object.values(shown).filter((e) => !now[e.id]);
  if (changed.length + gone.length > 0) await post([...changed, ...gone.map(away)]);
  shown = now;
  if (gone.length > 0) await send("DELETE", { element_ids: gone.map((e) => e.id) });
}

/** Over what is there. Elements that are still moving start again with their new file or section. */
async function begin(els: El[], { from, ms }: Movement): Promise<void> {
  const over = () => Object.values(shown).filter((e) => (e["z_index"] as number) >= OVER);
  // The bar does not start an animation again that has come to its end. Then the view it led to comes first: it looks the same.
  if (Date.now() - playedAt > ms * 0.8 && over().length > 0) await replace(from);
  const ids = new Set(els.map((e) => e.id));
  const old = over().filter((e) => !ids.has(e.id));
  playedAt = Date.now();
  await post([...els, ...old.map(away)]);
  for (const e of old) delete shown[e.id];
  for (const e of els) shown[e.id] = e;
  if (old.length > 0) await send("DELETE", { element_ids: old.map((e) => e.id) });
}

async function pump(): Promise<void> {
  while (next && !closed) {
    const { els, first, play } = next;
    next = null;
    try {
      if (play) {
        await begin(els, play);
        continue;
      }
      if (first) {
        await post([first]);
        shown[first.id] = first;
      }
      await replace(els);
    } catch (err) {
      // Unknown state: a moment later everything is sent again.
      report(err);
      shown = {};
      if (retry === undefined && !closed) {
        retry = setTimeout(() => {
          retry = undefined;
          if (!next && !play) void show(els);
        }, 1000);
      }
    }
  }
}

export async function close(): Promise<void> {
  closed = true;
  next = null;
  if (retry !== undefined) clearTimeout(retry);
  await send("DELETE", {});
}

async function read(path: string): Promise<Record<string, unknown> | null> {
  try {
    const res = await fetch(`${BASE}/${path}`);
    return res.ok ? ((await res.json()) as Record<string, unknown>) : null;
  } catch {
    return null;
  }
}

/** The values from the settings screen; the firmware fills in the defaults of settings.json. */
export async function readSettings(): Promise<Record<string, unknown>> {
  return ((await read(`apps/settings?app_id=${APP}`))?.["values"] as Record<string, unknown> | undefined) ?? {};
}

/** False only when the bar says that it is not on Wi-Fi. */
export async function online(): Promise<boolean> {
  const state = (await read("wifi/status"))?.["state"];
  return typeof state !== "string" || state === "connected";
}
