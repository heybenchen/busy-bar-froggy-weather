// The forecast, and what it comes down to: one kind of weather and one of eight steps of warmth for the frog, two temperatures and a chance.

/** Development builds can point these at a stand-in. */
const FORECAST = import.meta.env.VITE_FORECAST_API || "https://api.open-meteo.com";
const LOCATE = "https://apps-api.busy.app/weather/v1/forecast";

const HOUR_MS = 3_600_000;
const DAY_MS = 24 * HOUR_MS;

export type Sky = "sunny" | "partly" | "cloudy" | "fog";
export type Fall = "rain" | "storm" | "snow";
export type Kind = Sky | Fall | "wind";

export type Place = { lat: number; lon: number };

export type Forecast = {
  offset: number;
  timezone: string;
  /** Midnight of the first day, as if the local clock ran on UTC. */
  start: number;
  nowCode: number;
  nowTemp: number | null;
  nowFeels: number | null;
  daylight: boolean;
  /** By hour from `start`. */
  codes: number[];
  chances: number[];
  /** In Celsius: what the air has, and how it feels. */
  temps: (number | null)[];
  feels: (number | null)[];
  /** By day from `start`, in Celsius and km/h. */
  highs: number[];
  lows: number[];
  winds: number[];
  uvs: number[];
};

/** Today by the hour, from midnight to midnight. */
export type Hours = {
  /** On the hour, the next midnight included: 25 of them. */
  temps: (number | null)[];
  /** During each of the 24 hours. */
  chances: number[];
  snows: boolean[];
  /** The time now, with its fraction. */
  hour: number;
  high: number;
  low: number;
};

export type Day = { kind: Kind; sky: Sky; high: number; low: number; chance: number; fall: Fall; weekday: string; step: number; bright: boolean };

/** Today and the days after it that the wheel goes through. One more is asked for, so that there are as many after midnight. */
export const DAYS = 6;

/** From here on a chance is worth showing, and an hour of rain worth dressing for. */
const CHANCE_SHOWN = 20;
const CHANCE_WET = 30;
const WINDY = 40;
/**
 * Where the clothes change, in felt degrees Celsius: parka, then beanie with scarf and jacket, beanie and jacket,
 * jacket, sweater, nothing much for two steps, swim ring. In Fahrenheit about 18, 34, 45, 55, 64, 73 and 82.
 */
const STEPS = [-8, 1, 7, 13, 18, 23, 28];
/** On a day that gets warmer than this, a thunderstorm is one of rain. */
const SNOWS_BELOW = 3;
/** A clear sky with this UV index calls for sunglasses. */
const BRIGHT_UV = 5;
/** The hours people are out in: they are what the frog dresses for. */
const OUT_FROM = 8;
const OUT_TO = 22;

type Answer = {
  utc_offset_seconds: number;
  timezone: string;
  current: { weather_code: number; is_day: number; temperature_2m?: number | null; apparent_temperature?: number | null };
  hourly: { weather_code: (number | null)[]; precipitation_probability: (number | null)[]; temperature_2m?: (number | null)[]; apparent_temperature?: (number | null)[] };
  daily: { time: string[]; temperature_2m_max: (number | null)[]; temperature_2m_min: (number | null)[]; wind_speed_10m_max: (number | null)[]; uv_index_max?: (number | null)[] };
};

/** The bar knows its city from its network address: BUSY's weather service tells, as in BUSY's own Weather app. */
export async function locate(): Promise<Place> {
  const res = await fetch(LOCATE, { dispatcher: { connect: { useDeviceKey: true } } } as RequestInit);
  if (!res.ok) throw new Error(`location: HTTP ${res.status}`);
  const at = ((await res.json()) as { location?: { latitude?: number; longitude?: number } }).location;
  if (typeof at?.latitude !== "number" || typeof at.longitude !== "number") throw new Error("location: no coordinates");
  return { lat: at.latitude, lon: at.longitude };
}

export async function fetchForecast({ lat, lon }: Place): Promise<Forecast> {
  const res = await fetch(
    `${FORECAST}/v1/forecast?latitude=${lat.toFixed(2)}&longitude=${lon.toFixed(2)}&timezone=auto&forecast_days=${DAYS + 1}` +
      "&current=weather_code,is_day,temperature_2m,apparent_temperature&hourly=weather_code,precipitation_probability,temperature_2m,apparent_temperature" +
      "&daily=temperature_2m_max,temperature_2m_min,wind_speed_10m_max,uv_index_max",
  );
  if (!res.ok) throw new Error(`forecast: HTTP ${res.status}`);
  const a = (await res.json()) as Answer;
  const start = Date.parse(`${a.daily.time[0]}T00:00:00Z`);
  if (!(start > 0) || typeof a.daily.temperature_2m_max[0] !== "number") throw new Error("forecast: no data");
  // The last day can come without values: it is left out.
  const days = a.daily.temperature_2m_max.filter((v, i) => typeof v === "number" && typeof a.daily.temperature_2m_min[i] === "number").length;
  return {
    offset: a.utc_offset_seconds * 1000,
    timezone: a.timezone,
    start,
    nowCode: a.current.weather_code,
    nowTemp: a.current.temperature_2m ?? null,
    nowFeels: a.current.apparent_temperature ?? null,
    daylight: a.current.is_day === 1,
    codes: a.hourly.weather_code.map((v) => v ?? 3),
    chances: a.hourly.precipitation_probability.map((v) => v ?? 0),
    temps: a.hourly.temperature_2m ?? [],
    feels: a.hourly.apparent_temperature ?? [],
    highs: a.daily.temperature_2m_max.slice(0, days) as number[],
    lows: a.daily.temperature_2m_min.slice(0, days) as number[],
    winds: a.daily.wind_speed_10m_max.map((v) => v ?? 0),
    uvs: (a.daily.uv_index_max ?? []).map((v) => v ?? 0),
  };
}

/** A WMO weather code as one of seven kinds. */
export function kindOf(code: number): Sky | Fall {
  if (code >= 95) return "storm";
  if (code >= 85 || (code >= 71 && code <= 77)) return "snow";
  if (code >= 51) return "rain";
  if (code >= 45) return "fog";
  return code >= 3 ? "cloudy" : code === 2 ? "partly" : "sunny";
}

/** What a run of hours comes down to. One overcast hour does not make an overcast day, but one thunderstorm does. */
function sum(codes: number[], chances: number[]): { sky: Sky; fall: Fall | null; snows: boolean; clear: boolean } {
  const n = Math.max(1, codes.length);
  let rain = 0, snow = 0, storm = 0, fog = 0, cloud = 0, likely = 0;
  codes.forEach((code, i) => {
    const kind = kindOf(code);
    if (kind === "fog") fog++;
    cloud += kind === "sunny" ? 0 : kind === "partly" ? 1 : 2;
    if (kind !== "rain" && kind !== "snow" && kind !== "storm") return;
    const chance = chances[i] ?? 0;
    if (kind === "snow") snow++;
    if (chance < CHANCE_WET) return;
    likely = Math.max(likely, chance);
    if (kind === "storm") storm++;
    else rain++;
  });
  const sky: Sky = fog * 3 >= n ? "fog" : cloud / n < 0.6 ? "sunny" : cloud / n < 1.5 ? "partly" : "cloudy";
  const wet = rain + storm >= 2 || (rain + storm === 1 && (likely >= 60 || n <= 3));
  const snows = snow * 2 > codes.filter((c) => c >= 51).length;
  return { sky, fall: storm > 0 ? "storm" : !wet ? null : snows ? "snow" : "rain", snows, clear: codes.filter((c) => c === 0).length >= n * 0.7 };
}

/** 0 for the parka to 7 for the swim ring. */
export const stepOf = (felt: number) => STEPS.filter((s) => felt >= s).length;

/** How a day feels on average, over the hours out that are left of it. Late in the evening: over what is left. */
function feltOn(f: Forecast, d: number, hour: number): number | null {
  const from = hour >= OUT_TO ? hour : Math.max(hour, OUT_FROM);
  const values = f.feels.slice(d * 24 + from, d * 24 + Math.max(OUT_TO, from + 1)).filter((v) => typeof v === "number");
  return values.length === 0 ? null : values.reduce((a, b) => a + b, 0) / values.length;
}

/** The place of the local day in the forecast: 0, or 1 when midnight has passed since it was fetched. */
export const dayIndex = (f: Forecast, now: number) => Math.floor((now + f.offset - f.start) / DAY_MS);

/** Two letters: three days share 72 pixels. */
const WEEKDAYS = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"];

/** Day `d` between two of its hours, or null when the forecast does not reach that far. */
function day(f: Forecast, d: number, from: number, to: number, live: boolean, shift: number): Day | null {
  const high = f.highs[d], low = f.lows[d];
  if (high === undefined || low === undefined) return null;
  const codes = f.codes.slice(d * 24 + from, d * 24 + to);
  const chances = f.chances.slice(d * 24 + from, d * 24 + to);
  const chance = Math.max(0, ...chances);
  // For "right now" there is one hour to go by, and it is certain.
  const { sky, fall, snows, clear } = live ? sum([f.nowCode], [100]) : sum(codes, chances);
  const wind = f.winds[d] ?? 0;
  const felt = (live ? f.nowFeels : feltOn(f, d, from)) ?? (high + low) / 2;
  const step = stepOf(felt + shift);
  // At the two coldest steps a storm is a snowstorm, and so is snow in a strong wind. But the steps go by how it feels:
  // when only the wind makes it freezing, a thunderstorm still brings rain.
  const blizzard = step <= 1 && ((fall === "storm" && high <= SNOWS_BELOW) || (fall === "snow" && wind >= WINDY));
  const kind: Kind = blizzard ? "storm" : fall ?? (wind >= WINDY ? "wind" : sky);
  return {
    kind, sky, high, low, chance, step,
    fall: blizzard ? "snow" : fall ?? (snows || high <= 0 ? "snow" : "rain"),
    weekday: WEEKDAYS[new Date(f.start + d * DAY_MS).getUTCDay()]!,
    bright: clear && (f.uvs[d] ?? 0) >= BRIGHT_UV,
  };
}

/** Today from this hour on, for a frog that feels it `shift` degrees warmer than most: once the rain has passed, the raincoat comes off. Before six it is the day to come. */
export function today(f: Forecast, now: number, live: boolean, shift = 0): Day | null {
  const d = dayIndex(f, now);
  const hour = Math.floor((now + f.offset - f.start - d * DAY_MS) / HOUR_MS);
  return d < 0 ? null : day(f, d, hour < 6 ? 6 : hour, 24, live, shift);
}

/** Today for what is left of it, as beside the frog, and the days after it by their waking hours. */
export function week(f: Forecast, now: number): Day[] {
  const d = dayIndex(f, now);
  const first = today(f, now, false);
  if (!first) return [];
  const rest = Array.from({ length: DAYS - 1 }, (_, n) => day(f, d + n + 1, 7, 22, false, 0));
  return [first, ...rest.filter((x) => x !== null)];
}

/** What it is like outside at this moment. */
export type Now = { temp: number | null; kind: Sky | Fall };

/** From the measurement that came with the forecast, `age` ms ago; when that is old, from the forecast for this hour. */
export function current(f: Forecast, now: number, age: number): Now {
  const i = Math.floor((now + f.offset - f.start) / HOUR_MS);
  const fresh = age < HOUR_MS;
  return {
    temp: (fresh ? f.nowTemp : null) ?? f.temps[i] ?? null,
    kind: kindOf(fresh ? f.nowCode : (f.codes[i] ?? f.nowCode)),
  };
}

export function hours(f: Forecast, now: number): Hours | null {
  const d = dayIndex(f, now);
  const high = f.highs[d], low = f.lows[d];
  if (high === undefined || low === undefined) return null;
  const at = d * 24;
  const temps = Array.from({ length: 25 }, (_, h) => f.temps[at + h] ?? null);
  // The chance that comes with an hour is that of the 60 minutes before it.
  const slots = Array.from({ length: 24 }, (_, h) => at + h + 1);
  return {
    temps, high, low,
    chances: slots.map((i) => f.chances[i] ?? 0),
    snows: slots.map((i) => {
      const kind = kindOf(f.codes[i] ?? 0);
      return kind === "snow" || (kind !== "rain" && kind !== "storm" && (f.temps[i] ?? high) <= 0);
    }),
    hour: (now + f.offset - f.start - d * DAY_MS) / HOUR_MS,
  };
}

export const chanceShown = (d: Day) => d.chance >= CHANCE_SHOWN;

/** Fahrenheit is what the United States use; the forecast names the time zone. */
export const usesFahrenheit = (timezone: string) =>
  /^(America\/(New_York|Detroit|Chicago|Menominee|Denver|Boise|Phoenix|Los_Angeles|Anchorage|Juneau|Sitka|Metlakatla|Yakutat|Nome|Adak|Puerto_Rico|Indiana\/.*|Kentucky\/.*|North_Dakota\/.*)|Pacific\/Honolulu)$/.test(timezone);
