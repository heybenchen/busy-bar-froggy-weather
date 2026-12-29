import { away, close, failures as lost, online, play, readSettings, report, show, type El } from "./device.ts";
import { act, actsOf, curtain, daysScreen, dayOf, homeScreen, hop, hourlyScreen, loadingScreen, lostScreen, SCENES, sceneOf, type View } from "./screen.ts";
import { across, BACKDROP, PAGE, PAGE_MS, slide, slideMs, type Side, type Way } from "./slides.ts";
import { current, fetchForecast, hours, locate, today, usesFahrenheit, week, type Forecast, type Place } from "./weather.ts";

const REFRESH_MS = 15 * 60_000;
/** After a failure the next try comes sooner, then less and less often. */
const RETRY_MS = [3_000, 6_000, 12_000, 30_000, 60_000];
/** A forecast this old is still shown through an outage. */
const STALE_MS = 6 * 3_600_000;
/** Midnight and the hour are noticed within this time. */
const TICK_MS = 4_000;
/** The first failures right after the bar starts are usually its Wi-Fi joining: the tadpole swims on. */
const PATIENCE = 2;
/** In the parade: how long each frog stays. */
const PARADE_MS = 12_000;
/** The hop lasts 3.2 seconds; a little more for the bar to take it up. */
const HOP_MS = 3_800;
const PLACE_KEY = "place";

let fixed: Place | null = null;
let found: Place | null = null;
let units = "auto";
let live = false;
let parade = false;
/** Whether the day's high and low stand beside the frog. */
let range = true;
/** In degrees Celsius: what the setting adds to how warm it feels. */
let shift = 0;

let forecast: Forecast | null = null;
let fetchedAt = 0;
let failures = 0;
let trouble: [string, string] | null = null;

/**
 * The three views, one below the other: the frog, the day by the hour, the days. The days have pages, side by side. A
 * tick of the wheel goes to the next stop: a view, or a page of the days.
 */
const HOURLY = 1;
const DAYS = 2;
let stop = 0;
const viewOf = (n: number) => Math.min(n, DAYS);
/** Until this time something slides, and nothing else is drawn. */
let slidingUntil = 0;
let settle: ReturnType<typeof setTimeout> | undefined;
/** When the views that slide have arrived. */
let slidEnd = 0;
/** Where the wheel wants to go. The pages of the days scroll by one after the other, however fast it turns. */
let goal = 0;
let paging: ReturnType<typeof setTimeout> | undefined;

/**
 * The files that scroll the days, open and out of sight. That takes the bar more than a second, so it is done while nothing
 * moves, and before the days are there.
 */
let ready: El[] = [];
/** What they are ready for; empty when they are not. */
let readyFor = "";
let preparing = false;
/** After a request that failed the display is cleared, and the files with it. */
let lostBefore = 0;
/** Opened with one request: the bar does nothing else meanwhile. */
const LOAD = 3;
/** Open files cost the bar a little all the time. With the frog they are open only for a while after someone was here. */
let touchedAt = 0;
const KEEP_MS = 120_000;
/** Until then the frog answers, and nothing disturbs it. */
let petUntil = 0;
const PET_MS = 4_500;
const near = () => stop >= HOURLY || Date.now() - touchedAt < KEEP_MS;

/** When the chart will be complete. Left before that, it does not show up only to go. */
let drawnAt = 0;

/** How often the frog has been petted: each press brings the next reaction. */
let pets = 0;
let hops = 0;
/** The frog that crosses the forecast, and until when. */
let hopping: El | null = null;
let hopUntil = 0;
let step = 0;
let stepAt = 0;
let stopped = false;
let timer: ReturnType<typeof setTimeout> | undefined;

type Views = { scene: string; at: View[] };

let made: Views | null = null;
let madeKey = "";
let madeOf: Forecast | null = null;

/** Every stop of the wheel, or null without a forecast. Made at most once a minute, so that the wheel never waits for it. */
function views(): Views | null {
  const now = Date.now();
  const key = `${Math.floor(now / 60_000)} ${step}`;
  if (forecast === madeOf && key === madeKey) return made;
  madeOf = forecast;
  madeKey = key;
  made = null;
  const age = now - fetchedAt;
  let d = forecast && age < STALE_MS ? today(forecast, now, live, shift) : null;
  const h = forecast && hours(forecast, now);
  if (!forecast || !d || !h) return null;
  const fahrenheit = units === "fahrenheit" || (units === "auto" && usesFahrenheit(forecast.timezone));
  let outside = current(forecast, now, age);
  let daylight = forecast.daylight;
  let scene = sceneOf(d, daylight);
  if (parade) {
    // In the parade the numbers go with the frog, not with the day.
    scene = SCENES[step % SCENES.length]!;
    ({ day: d, daylight } = dayOf(scene));
    outside = { temp: d.high - 2, kind: d.sky };
  }
  const days = week(forecast, now);
  const at = [homeScreen(d, outside, scene, daylight, fahrenheit, range), hourlyScreen(h, fahrenheit)];
  // Full pages only. The forecast has always enough days for both.
  for (let from = 0; from === 0 || from + PAGE <= days.length; from += PAGE) at.push(daysScreen(days, from, fahrenheit));
  made = { scene, at };
  return made;
}

/** What is on the display when nothing slides. */
function picture(): El[] {
  const all = views();
  if (!all) return trouble ? lostScreen(...trouble) : loadingScreen();
  stop = Math.min(stop, all.at.length - 1);
  goal = Math.min(goal, all.at.length - 1);
  if (lost !== lostBefore) {
    lostBefore = lost;
    ready = [];
    readyFor = "";
  }
  const els = [...all.at[stop]!.els, ...ready];
  return hopping && Date.now() < hopUntil ? [...els, hopping] : els;
}

function paint(): void {
  if (stopped || Date.now() < slidingUntil) return;
  if (ready.length > 0 && !near()) {
    ready = [];
    readyFor = "";
  }
  void show(picture());
  void prepare();
}

/** How the days scroll from here, and a name for it. Null without a second page. */
function scroll(all: Views): { side: Side; els: (rest: boolean) => El[]; key: string } | null {
  const left = all.at[DAYS]!.parts, right = all.at[DAYS + 1]?.parts;
  if (!right) return null;
  const side = stop <= DAYS ? "l" : "r";
  const key = [side, ...[...left, ...right].map((p) => p.section)].join();
  return { side, els: (rest) => across(left, right, side, rest), key };
}

/** Opens the files for the next scroll of the days, a few at a time. Each goes the way back once, unseen: that ends where the scroll begins. */
async function prepare(): Promise<void> {
  if (preparing) return;
  preparing = true;
  const still = () => !stopped && slidingUntil === 0 && paging === undefined && near() && (stop !== 0 || Date.now() >= petUntil);
  let key = "";
  try {
    for (let i = 0; still(); i += LOAD) {
      const all = views();
      const next = all && scroll(all);
      // New numbers or a failure in between: the next repaint begins anew.
      if (!next || next.key === readyFor || (i > 0 && (next.key !== key || lost !== lostBefore))) return;
      key = next.key;
      const wait = next.els(true).map(away);
      if (i >= wait.length) {
        readyFor = key;
        return;
      }
      readyFor = "";
      const back = across(all.at[DAYS]!.parts, all.at[DAYS + 1]!.parts, next.side === "l" ? "r" : "l", false).map(away);
      const rest = ready.slice(i + LOAD);
      ready = [...wait.slice(0, i + LOAD), ...rest];
      await show(picture(), back.slice(i, i + LOAD));
      // Something moves again: perhaps these were not sent any more.
      if (!still()) ready = [...wait.slice(0, i), ...rest];
    }
  } finally {
    preparing = false;
  }
}

function settled(): void {
  slidingUntil = 0;
  paint();
}

/** The page has arrived: on to the next, if the wheel has turned further. */
function arrived(): void {
  paging = undefined;
  if (!stopped && goal !== stop) go(stop + Math.sign(goal - stop), goal);
}

/** To another stop, `then` further on. Whatever slides at the moment gives way. */
function go(to: number, then = to): void {
  const all = views();
  const from = all?.at[stop], into = all?.at[to];
  if (!from || !into || to === stop) return;
  const a = viewOf(stop), b = viewOf(to);
  if (a === b) {
    if (slidingUntil === 0 || paging !== undefined || Date.now() >= slidEnd) void page(to, then, all);
    else {
      // The days are still coming in: first that.
      goal = then;
      paging = setTimeout(arrived, slidEnd - Date.now());
    }
    return;
  }
  const way: Way = b > a ? "u" : "d";
  const chart = (view: View) => view.els.find((e) => e.id === "chart")!;
  const over = b === HOURLY ? [chart(into), curtain("open")] : a === HOURLY && Date.now() >= drawnAt ? [chart(from), curtain(way === "u" ? "u" : "d")] : [];
  stop = to;
  goal = then;
  if (paging !== undefined) clearTimeout(paging);
  const ms = slideMs(b === HOURLY);
  if (b === HOURLY) drawnAt = Date.now() + ms;
  // The next tick cuts in at once, unless the wheel has more stops waiting.
  const waits = then !== to;
  paging = waits ? setTimeout(arrived, 3000) : undefined;
  hopUntil = 0;
  slidingUntil = Infinity;
  slidEnd = Date.now() + ms + 50;
  if (settle !== undefined) clearTimeout(settle);
  // With a good reserve for a bar that is busy: the last pictures hardly differ. The time counts from the moment the bar
  // has begun, unless the next tick has come in the meantime.
  const id = (settle = setTimeout(settled, 3000));
  void play(slide(from.parts, into.parts, way, over), [...from.els, ...ready], ms).then(() => {
    if (settle !== id || stopped) return;
    clearTimeout(id);
    settle = setTimeout(settled, ms * 1.5 + 80);
    if (waits) {
      clearTimeout(paging);
      paging = setTimeout(arrived, slideMs(false));
    }
  });
}

/** From one page of the days to the other. If the files are not open yet, at once and without a scroll: the wheel does not wait. */
async function page(to: number, then: number, all: Views): Promise<void> {
  if (settle !== undefined) clearTimeout(settle);
  if (paging !== undefined) clearTimeout(paging);
  const id = (paging = setTimeout(arrived, 5000));
  goal = then;
  hopUntil = 0;
  const next = scroll(all)!;
  const from = picture();
  stop = to;
  if (next.key === readyFor) {
    slidingUntil = Infinity;
    const wait = next.els(true);
    const began = Date.now();
    await play([BACKDROP, ...next.els(false)], from, PAGE_MS, wait);
    // They rest now where the way back begins, if the bar has heard of it before the end.
    const inTime = Date.now() - began < PAGE_MS * 0.8;
    ready = inTime ? wait.map(away) : [];
    readyFor = inTime ? scroll(all)!.key : "";
    if (paging !== id || stopped) return;
    settle = setTimeout(settled, PAGE_MS * 1.5 + 80);
    paging = setTimeout(arrived, PAGE_MS);
  } else {
    slidingUntil = 0;
    await show(picture());
    if (paging !== id || stopped) return;
    arrived();
    paint();
  }
  clearTimeout(id);
}

/** Start: the frog is petted, and answers with something that fits its weather. Over the other views it hops through. */
function pet(): void {
  const all = views();
  // Pressed while the views still slide: they are there now.
  if (settle !== undefined) clearTimeout(settle);
  settle = undefined;
  slidingUntil = 0;
  if (paging !== undefined) clearTimeout(paging);
  paging = undefined;
  goal = stop;
  if (all && stop !== 0) {
    hopping = hop(hops++ % 2 === 0 ? "right" : "left");
    hopUntil = Date.now() + HOP_MS;
    paint();
    return;
  }
  const scene = all ? all.scene : trouble ? "lost" : "load";
  const acts = actsOf(scene);
  if (acts === 0) return;
  petUntil = Date.now() + PET_MS;
  void show(picture(), [act(scene, pets++ % acts)]);
  stepAt = Date.now();
}

/** One tick of the wheel is one stop, on or back. */
function turn(delta: 1 | -1): void {
  const all = views();
  if (!all) return;
  if (parade && stop === 0) {
    step = (step + (delta > 0 ? 1 : SCENES.length - 1)) % SCENES.length;
    stepAt = Date.now();
    pets = 0;
    paint();
    return;
  }
  const to = goal + delta;
  if (to < 0 || to >= all.at.length) return;
  if (paging !== undefined) goal = to;
  else go(to);
}

/** Where the bar is: the setting, or what its network address says; the last answer serves when there is none. */
async function place(): Promise<Place> {
  if (fixed) return fixed;
  if (found) return found;
  try {
    found = await locate();
    localStorage.setItem(PLACE_KEY, JSON.stringify(found));
    return found;
  } catch (err) {
    const kept = localStorage.getItem(PLACE_KEY);
    if (!kept) throw err;
    report(err);
    return JSON.parse(kept) as Place;
  }
}

async function refresh(): Promise<void> {
  try {
    forecast = await fetchForecast(await place());
    fetchedAt = Date.now();
    failures = 0;
    trouble = null;
  } catch (err) {
    report(err);
    failures++;
    if (failures > PATIENCE) trouble = (await online()) ? ["No data", "Retrying"] : ["No Wi-Fi", "Retrying"];
  }
  if (stopped) return;
  paint();
  timer = setTimeout(() => void refresh(), failures === 0 ? REFRESH_MS : RETRY_MS[Math.min(failures, RETRY_MS.length) - 1]!);
}

async function start(): Promise<void> {
  const s = await readSettings();
  const at = s["location"] as { mode?: string; lat?: number; lon?: number } | undefined;
  if (at?.mode === "fixed" && typeof at.lat === "number" && typeof at.lon === "number") fixed = { lat: at.lat, lon: at.lon };
  if (typeof s["units"] === "string") units = s["units"];
  live = s["dress"] === "now";
  shift = s["feels"] === "warm" ? 4 : s["feels"] === "cold" ? -4 : 0;
  parade = s["parade"] === true;
  range = s["range"] !== false;
  stepAt = touchedAt = Date.now();
  await refresh();
}

function main(): void {
  paint();
  const ticker = setInterval(() => {
    if (parade && stop === 0 && Date.now() - stepAt >= PARADE_MS) turn(1);
    else paint();
  }, TICK_MS);
  void start().catch(report);

  const unbind = listen("input", (event) => {
    if (stopped) return;
    touchedAt = Date.now();
    if (event.key === "encoder") return turn(event.delta);
    if (event.action !== "short") return;
    if (event.key === "ok" && forecast) {
      // The frog, the hours, the days, and round again.
      go((viewOf(stop) + 1) % (DAYS + 1));
    } else if (event.key === "start") pet();
    else if (event.key === "back") {
      stopped = true;
      clearInterval(ticker);
      if (settle !== undefined) clearTimeout(settle);
      if (paging !== undefined) clearTimeout(paging);
      if (timer !== undefined) clearTimeout(timer);
      void close().catch(report);
      // Not from inside the handler itself: it is what keeps the app alive.
      setTimeout(unbind, 0);
    }
  });
}

main();
