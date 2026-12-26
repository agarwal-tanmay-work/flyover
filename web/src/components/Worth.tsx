import { useId, useState, type CSSProperties } from "react";
import { whole } from "../lib/format";

/** Nilsson's rule, also used by the World Health Organization: the risk of a fatal crash follows the fourth power of the speed. */
export const riskLeft = (from: number, to: number) => (to / from) ** 4;

/** What a slow-down is worth. With `ask`, the visitor can enter the deaths on this road. */
export function Worth({ from, ask = false }: { from: number; ask?: boolean }) {
  const [less, setLess] = useState(5);
  const [deaths, setDeaths] = useState("10");
  const id = useId();
  const start = Math.round(from);
  const left = riskLeft(start, start - less);
  const lives = Math.max(0, Number(deaths) || 0) * (1 - left);
  return (
    <div className="card pad worth">
      <div>
        <p className="soft">If the traffic drives {less} km/h slower, {start - less} instead of {start}</p>
        <p className="big" style={{ marginTop: 10 }}>{Math.round((1 - left) * 100)}% less risk</p>
        <p className="soft" style={{ marginTop: 8 }}>of a fatal crash</p>
      </div>
      <div className="bar" aria-hidden="true"><div style={{ transform: `scaleX(${left})` }} /><span>{less > 2 ? "gone" : ""}</span></div>
      <label className="slide" htmlFor={id}>
        <span className="hide">Kilometres per hour slower</span>
        <input id={id} type="range" min={0} max={15} step={1} value={less} style={{ "--part": `${(less / 15) * 100}%` } as CSSProperties} onChange={(e) => setLess(Number(e.target.value))} aria-valuetext={`${less} km/h slower`} />
      </label>
      <div className="ends" aria-hidden="true"><span>no change</span><span>15 km/h slower</span></div>
      {ask && (
        <div className="field">
          <label htmlFor={`${id}-d`}>Deaths on this road in one year, from the police records</label>
          <input id={`${id}-d`} type="number" min={0} max={999} inputMode="numeric" value={deaths} onChange={(e) => setDeaths(e.target.value)} />
          <p>That would be about <strong>{lives < 10 ? lives.toFixed(1) : whole(lives)} fewer deaths a year</strong>.</p>
        </div>
      )}
      <p className="soft small">The rule: 1% less speed means about 4% less risk. The World Health Organization uses it too. It is a rule of thumb for all traffic together, not a forecast.</p>
    </div>
  );
}
