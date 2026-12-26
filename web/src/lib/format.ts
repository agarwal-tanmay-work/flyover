import type { Pass } from "./data";

const INDIA = "Asia/Kolkata";

export const whole = (n: number | null | undefined) => (n == null ? "–" : Math.round(n).toLocaleString("en-IN"));

export const signed = (n: number) => `${n > 0.05 ? "+" : n < -0.05 ? "−" : ""}${Math.abs(n).toFixed(1)}`;

export const day = (iso: string, long = false) =>
  new Date(iso.length === 10 ? `${iso}T12:00:00Z` : iso).toLocaleDateString("en-IN", {
    day: "numeric", month: long ? "long" : "short", year: "numeric", timeZone: INDIA,
  });

export const clock = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit", timeZone: INDIA }).toLowerCase();

const TEN_DAYS = 10 * 86_400_000;

/** Every satellite crosses the same spot again after exactly ten days. */
export function nextFlyover(passes: Pass[], now = Date.now()): { when: Date; satellite: string } | null {
  let best: { when: Date; satellite: string } | null = null;
  for (const { satellite, seen } of passes) {
    const last = Date.parse(seen);
    const when = new Date(last + Math.ceil((now - last) / TEN_DAYS) * TEN_DAYS);
    if (!best || when < best.when) best = { when, satellite: `Sentinel-${satellite.slice(1)}` };
  }
  return best;
}

export function flyoverText(passes: Pass[]): string {
  const next = nextFlyover(passes);
  if (!next) return "";
  const date = next.when.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", timeZone: INDIA });
  return `${date}, ${clock(next.when.toISOString()).replace(" ", "\u00a0")}`;
}

/** The European Space Agency's own viewer, opened at the same photo and place. */
export function officialPhoto(lat: number, lon: number, iso: string): string {
  const date = iso.slice(0, 10);
  const query = new URLSearchParams({
    zoom: "17", lat: lat.toFixed(5), lng: lon.toFixed(5), themeId: "DEFAULT-THEME", datasetId: "S2_L2A_CDAS",
    fromTime: `${date}T00:00:00.000Z`, toTime: `${date}T23:59:59.999Z`, layerId: "1_TRUE_COLOR",
  });
  return `https://browser.dataspace.copernicus.eu/?${query}`;
}
