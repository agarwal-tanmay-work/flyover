import type { CSSProperties } from "react";
import { useSeen } from "../lib/motion";

const share = (iso: string, from: number, to: number) => (Date.parse(iso.slice(0, 10)) - from) / (to - from);

/** Every clear photo on a line of years. With a fix, the photos after it are orange. */
export function Years({ dates, fix, what }: { dates: string[]; fix?: string; what?: string }) {
  const ref = useSeen<HTMLDivElement>();
  if (!dates.length) return null;
  const first = Number(dates[0].slice(0, 4));
  const last = Number(dates.at(-1)!.slice(0, 4));
  const from = Date.UTC(first, 0, 1);
  const to = Date.UTC(last + 1, 0, 1);
  const at = fix ? share(fix, from, to) : 0;
  return (
    <div className="years" ref={ref} role="img" aria-label={`${dates.length} photos from ${first} to ${last}${fix ? `, ${dates.filter((d) => d >= fix).length} of them after the fix` : ""}`}>
      <div className="axis" />
      {dates.map((d, i) => <div key={d} className="day" style={{ left: `${share(d, from, to) * 100}%`, "--i": i, "--c": fix && d >= fix ? "var(--after)" : "var(--before)" } as CSSProperties} />)}
      {Array.from({ length: last - first + 1 }, (_, i) => <span key={i} className="year num" style={{ left: `${((Date.UTC(first + i, 6, 1) - from) / (to - from)) * 100}%` }}>{first + i}</span>)}
      {fix && <div className={at > 0.55 ? "fix right" : "fix"} style={{ left: `${at * 100}%` }}><span>{what}</span></div>}
    </div>
  );
}
