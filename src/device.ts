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
type Movement = { from: El[]; ms: number; after: El[] };
type Frame = { els: El[]; first: El[]; play: Movement | null };
let next: Frame | null = null;
let pumping: Promise<void> | null = null;
let retry: ReturnType<typeof setTimeout> | undefined;
let closed = false;
/** Grows with every request that failed: then it isn't known what the bar still has. */
export let failures = 0;
let unsure = false;

const same = (a: El | undefined, b: El) => a !== undefined && (a === b || (a.y === b.y && JSON.stringify(a) === JSON.stringify(b)));
/**
 * Out of sight: what is gone leaves the display in the same request that brings the new, so nothing blinks. Then it is
 * removed. The files of the next movement wait there too.
 */
const AWAY = -200;
export const away = (e: El): El => ({ ...e, y: AWAY });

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
 * sent on its own just before: what plays once, under the ids of what takes over from it.
 */
export function show(els: El[], first: El[] = []): Promise<void> {
  // A plain repaint does not swallow a reaction that is still waiting to be sent.
  return push({ els, first: first.length > 0 ? first : (next?.first ?? []), play: null });
}

/**
 * Starts a movement of `ms`, all of it with one request: elements that lie `OVER` what is shown, which stays as it is.
 * The next `show` takes them away. `from` is the view that is left. `after` goes out right behind: what is to follow.
 */
export const play = (els: El[], from: El[], ms: number, after: El[] = []): Promise<void> => push({ els, first: [], play: { from, ms, after } });
/** When the last movement began. */
let playedAt = 0;

/** Exactly these elements, with one request; then what is gone is removed. */
async function replace(els: El[]): Promise<void> {
  const now: Record<string, El> = {};
  for (const e of els) now[e.id] = e;
  const changed = els.filter((e) => !same(shown[e.id], e));
  const gone = Object.values(shown).filter((e) => !now[e.id]);
  for (const e of gone) if (e.y !== AWAY) changed.push(away(e));
  if (changed.length > 0) await post(changed);
  shown = now;
  if (gone.length > 0) await send("DELETE", { element_ids: gone.map((e) => e.id) });
}

/** Over what is there. Elements that are still moving start again with their new file or section. */
async function begin(els: El[], { from, ms, after }: Movement): Promise<void> {
  const over = () => Object.values(shown).filter((e) => (e["z_index"] as number) >= OVER && e.y !== AWAY);
  // The bar does not start an animation again that has come to its end. Then the view it led to comes first: it looks the same.
  if (after.length === 0 && Date.now() - playedAt > ms * 0.8 && over().length > 0) await replace(from);
  const ids = new Set(els.map((e) => e.id));
  const old = over().filter((e) => !ids.has(e.id));
  playedAt = Date.now();
  await post([...els, ...old.map(away)]);
  for (const e of old) delete shown[e.id];
  for (const e of els) shown[e.id] = e;
  if (after.length > 0) await post(after);
  for (const e of after) shown[e.id] = e;
  if (old.length > 0) await send("DELETE", { element_ids: old.map((e) => e.id) });
}

async function pump(): Promise<void> {
  while (next && !closed) {
    const { els, first, play } = next;
    next = null;
    try {
      if (unsure) {
        await send("DELETE", {});
        unsure = false;
        if (play) await replace(play.from);
      }
      if (play) {
        await begin(els, play);
        continue;
      }
      if (first.length > 0) {
        await post(first);
        for (const e of first) shown[e.id] = e;
      }
      await replace(els);
    } catch (err) {
      // Unknown state: a moment later the display is cleared and everything is sent again.
      report(err);
      failures++;
      unsure = true;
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
