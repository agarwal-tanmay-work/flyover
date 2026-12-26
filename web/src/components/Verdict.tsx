import type { CSSProperties } from "react";
import type { Answer } from "../lib/data";
import { signed, whole } from "../lib/format";
import { useSeen } from "../lib/motion";
import { Rise, Title } from "./Type";

export interface Settled { answer: Answer; change: number | null; low: number | null; high: number | null; before: number | null; after: number | null; ways: { way: string; answer: Answer; change: number | null; low: number | null; high: number | null }[]; places?: Part[]; km?: number }

export interface Part { name: string; before: number | null; after: number | null; vehicles_before: number; vehicles_after: number; days_before: number; days_after: number }

const SAID: Record<Answer, string> = {
  slower: "Yes, they are *slower*",
  faster: "No, they are *faster*",
  "no change": "No clear *change*",
  "cannot tell yet": "Cannot tell *yet*",
};

/** What can be said about a slow-down when none was found. */
const without = (low: number) => (low > 0 ? "A slow-down can be ruled out." : `A slow-down of more than ${Math.max(1, Math.ceil(-low))}\u00a0km/h can be ruled out.`);

type Counts = Pick<Part, "vehicles_before" | "vehicles_after" | "days_before" | "days_after">;

/** `verdict`: the numbers of this one road, when the verdict is not made of several parts. `title` and `lead` replace the usual words. */
export function Call({ settled, verdict, title, lead }: { settled: Settled; verdict?: Counts; title?: string; lead?: string }) {
  const parts = settled.places ?? [];
  const sum = (pick: (p: Counts) => number) => (parts.length ? parts : verdict ? [verdict] : []).reduce((total, p) => total + pick(p), 0);
  const changes = settled.ways.map((w) => w.change).filter((c): c is number => c != null);
  return (
    <div className="call">
      <div>
        <Title text={title ?? (settled.answer === "no change" && (settled.low ?? 0) > 0 ? "No, they are *not slower*" : SAID[settled.answer])} as="h3" />
        <Rise i={3}>
          <p className="lead" style={{ marginTop: 18, maxWidth: "31em" }}>
            {lead && `${lead} `}
            {changes.length
              ? `Measured six ways, the change came out between ${signed(Math.min(...changes))} and ${signed(Math.max(...changes))}\u00a0km/h.`
              : "Too few vehicles were found before or after the fix."}
            {settled.answer === "no change" && settled.low != null && ` ${without(settled.low)}`}
            {settled.answer === "cannot tell yet" && changes.length > 0 && " The six ways do not agree well enough for a verdict."}
          </p>
        </Rise>
      </div>
      <dl className="facts">
        <div><dt>Before the fix</dt><dd>{whole(settled.before)} km/h</dd></div>
        <div><dt>After the fix</dt><dd>{whole(settled.after)} km/h</dd></div>
        <div><dt>Vehicles</dt><dd>{whole(sum((p) => p.vehicles_before + p.vehicles_after))}</dd></div>
        {settled.km && parts.length > 1
          ? <div><dt>Road, in {parts.length} parts</dt><dd>{whole(settled.km)} km</dd></div>
          : <div><dt>Clear days</dt><dd>{whole(sum((p) => p.days_before + p.days_after))}</dd></div>}
      </dl>
    </div>
  );
}

const upper = (text: string) => text[0].toUpperCase() + text.slice(1);

/** The same question answered six ways: a dot for each answer, a bar for its likely range. */
export function Six({ settled }: { settled: Settled }) {
  const ref = useSeen<HTMLUListElement>();
  const known = settled.ways.filter((w) => w.low != null && w.high != null);
  const reach = Math.max(6, Math.ceil(Math.max(0, ...known.flatMap((w) => [Math.abs(w.low!), Math.abs(w.high!)]))) + 1);
  const at = (v: number) => ((v + reach) / (2 * reach)) * 100;
  return (
    <>
      <ul className="six" ref={ref} aria-hidden="true">
        {settled.ways.map((w, i) => (
          <li key={w.way} style={{ "--i": i } as CSSProperties}>
            <span>{upper(w.way).replace(" as background", "")}</span>
            <span className="track">
              {w.low != null && w.high != null && w.change != null && (
                <>
                  <span className="span" style={{ left: `${at(w.low)}%`, width: `${at(w.high) - at(w.low)}%`, transformOrigin: `${((w.change - w.low) / (w.high - w.low)) * 100}% 50%` }} />
                  <span className="dot" style={{ left: `${at(w.change)}%` }} />
                </>
              )}
            </span>
            <b>{w.change == null ? "–" : signed(w.change)}</b>
          </li>
        ))}
        <li className="ends-row"><span /><span className="ends"><span>{reach} km/h slower</span><span>0</span><span>{reach} faster</span></span><span /></li>
      </ul>
      <table className="hide">
        <caption>The same question answered six ways</caption>
        <thead><tr><th scope="col">Setting</th><th scope="col">Change</th><th scope="col">Likely range</th><th scope="col">Answer</th></tr></thead>
        <tbody>
          {settled.ways.map((w) => (
            <tr key={w.way}><td>{upper(w.way)}</td><td>{w.change == null ? "–" : signed(w.change)}</td><td>{w.low == null || w.high == null ? "–" : `${signed(w.low)} to ${signed(w.high)}`}</td><td>{w.answer}</td></tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
