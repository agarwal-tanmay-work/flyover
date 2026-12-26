import { useEffect, useState } from "react";

export type Answer = "slower" | "faster" | "no change" | "cannot tell yet";

export interface Pass { satellite: string; seen: string }

export interface Change { date: string; when?: string; what: string; months?: string; note?: string; source?: string }

export interface RoadRow {
  id: string; name: string; ref: string; state: string; lat: number; lon: number;
  average: number | null; low: number | null; high: number | null; everyone: number | null;
  count: number; looked: number; km: number; days: number; first: string; last: string;
  x: number; y: number; verdict: Answer | null; change: Change | null; next: Pass[]; hot: Hot | null;
}

/** The fastest kilometre of a road that has houses beside it. */
export interface Hot { km: number; average: number; low: number | null; high: number | null; vehicles: number; houses: number; place: string }

export interface Columns {
  day: number[]; side: number[]; km: number[]; lat: number[]; lon: number[]; speed: number[]; score: number[]; chip: number[];
  /** For how many vehicles each find stands: 1, or more where slow ones like it are often missed. */
  stands?: number[];
}

export interface Period { label: string; start: string; end: string; average: number | null; low: number | null; high: number | null; vehicles: number; days: number }

export interface Verdict {
  answer: Answer; before: number | null; after: number | null; change: number | null; low: number | null; high: number | null;
  vehicles_before: number; vehicles_after: number; days_before: number; days_after: number; risk_change: number | null; more_days: number;
}

export interface Kilometre {
  km: number; vehicles: number; average: number | null; low: number | null; high: number | null;
  lat: number; lon: number; houses: number | null; place?: string;
}

interface Group { average: number; low: number; high: number; vehicles: number }
export interface Villages { roads: number; villages: number; between_houses: Group; open_road: Group; seen: number; expected: number; ratio: number }

export interface Road {
  id: string; name: string; ref: string; state: string; lat: number; lon: number; km: number[];
  scenes: { id: string; time: string }[]; vehicles: Columns; mistakes: Columns; looked: number; too_fast: number;
  average: number | null; low: number | null; high: number | null; count: number; everyone: number | null;
  next: Pass[]; strip: boolean; houses?: number[][]; kilometres?: Kilometre[]; fenced?: boolean; clearest: number[]; periods?: Period[];
  change?: Change; verdict?: Verdict; fake?: { tries: number; false_alarms: number };
}

/** What the finds really were, by the Finnish road sensors: shares of all finds. */
interface Kinds { finds: number; trucks: number; vans: number; cars: number; unknown: number }
interface Era { photos: number; right: number; wrong: number; per_photo: number; average: number | null }
interface Eras { old: Era; new: Era }

/** All tests of the method, as written by tools/build_proof.py. */
export interface Proofs {
  sensors: {
    roads: { name: string; orbit: number; satellite: number; sensor: number; days: number }[];
    trucks: { passed: number; found: number; luck: number; bias: number; miss: number; stations: number };
    slow_roads: { passed: number; found: number; stations: number };
    all_checks: { count: number; miss: number; worst: number };
    quiet: { count: number; miss: number };
    busy: { count: number; miss: number };
    who: { trucks: Kinds; faster: Kinds; satellite: number; sensor: number };
  };
  toll: { edges: number[]; rate: number[]; open: number; gates: number };
  direction: { checks: number; right: number; expressway: { predicted: number; forwards: number; backwards: number }[] };
  planted: { true: number[]; plain: number[]; corrected: number[]; found: number[]; planted: number[] };
  brakes: { road: string; slowed: number; days: number; tries: number; slower: number; same: number; faster: number; measured: number; spread: number }[];
  speed_gun: {
    debra: { gun: number; km: number; vehicles: number; average: number; fast: number; low: number; high: number; fast_as_read: number };
    karnal: { loaded: number; empty: number; buses: number; year: number; average: number; low: number; high: number; vehicles: number };
  };
  satellites: { one: string; other: string; roads: number; vehicles: number; difference: number; low: number; high: number }[];
  old_photos: { first_version: Eras; corrected: Eras; furthest_off_m: number };
  radar: { finland: { trucks: number; strength: number; offset_m: number; cars: number }; photos: number; roads: number };
}

export interface India { width: number; height: number; land: string[]; roads: Record<string, string> }

/** Houses stand beside at least 30% of this kilometre, and enough vehicles were seen for an average. */
export const livedIn = (k: Kilometre) => k.average != null && k.low != null && (k.houses ?? 0) >= 0.3;

/** Fastest first, judged by the lower end of the likely range, so that few vehicles and a lucky average do not win. */
export const bySpeed = (a: Kilometre, b: Kilometre) => b.low! - a.low!;

const cache = new Map<string, Promise<unknown>>();

export function get<T>(path: string): Promise<T> {
  let wait = cache.get(path) as Promise<T> | undefined;
  if (!wait) {
    wait = fetch(path).then((reply) => {
      if (!reply.ok) throw new Error(`Could not load ${path} (${reply.status}).`);
      return reply.json() as Promise<T>;
    });
    wait.catch(() => cache.delete(path));
    cache.set(path, wait);
  }
  return wait;
}

export type Loaded<T> = { state: "loading" } | { state: "error"; message: string } | { state: "ready"; value: T };

export function useData<T>(path: string | null): Loaded<T> {
  const [loaded, set] = useState<Loaded<T>>({ state: "loading" });
  useEffect(() => {
    if (!path) return;
    let live = true;
    set({ state: "loading" });
    get<T>(path).then(
      (value) => live && set({ state: "ready", value }),
      (error: Error) => live && set({ state: "error", message: error.message }),
    );
    return () => { live = false; };
  }, [path]);
  return loaded;
}
