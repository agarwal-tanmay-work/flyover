import { useEffect, useState } from "react";
import { Glow } from "../components/Sky";
import { Arrow, Head, Rise } from "../components/Type";
import { whole } from "../lib/format";
import { Link, useTitle } from "../lib/route";

interface Notes { metres: string; place: string; satellite: string; seconds: number[]; when: string[] }
const EMPTY: Notes = { metres: "200", place: "", satellite: "", seconds: [], when: [] };
const KEPT = "flyover-phone";
/** The same range of speeds that FLYOVER counts. */
const [SLOWEST, FASTEST] = [35, 100];
const ENOUGH = 30;

function saved(): Notes {
  try { return { ...EMPTY, ...JSON.parse(localStorage.getItem(KEPT) ?? "{}") }; } catch { return EMPTY; }
}

/** Times trucks between two marks. Accurate enough, because the small errors of the thumb cancel out over many trucks. */
export function Phone() {
  useTitle("Your phone as a speed gun");
  const [notes, set] = useState<Notes>(saved);
  const [begun, begin] = useState<number | null>(null);
  const [now, tick] = useState(0);
  const metres = Number(notes.metres) || 0;
  useEffect(() => { try { localStorage.setItem(KEPT, JSON.stringify(notes)); } catch { /* a private window keeps nothing */ } }, [notes]);
  useEffect(() => {
    if (begun === null) return;
    const timer = setInterval(() => tick(performance.now()), 90);
    return () => clearInterval(timer);
  }, [begun]);

  const speeds = notes.seconds.map((s) => (metres / s) * 3.6);
  const counted = speeds.filter((v) => v >= SLOWEST && v <= FASTEST);
  const average = counted.reduce((a, b) => a + b, 0) / Math.max(counted.length, 1);
  const spread = Math.sqrt(counted.reduce((a, b) => a + (b - average) ** 2, 0) / Math.max(counted.length - 1, 1));
  const range = (1.96 * spread) / Math.sqrt(Math.max(counted.length, 1));
  const satellite = Number(notes.satellite) || 0;
  const apart = Math.abs(average - satellite);
  const last = speeds.at(-1);

  const press = () => {
    const at = performance.now();
    if (begun === null) { begin(at); tick(at); return; }
    const seconds = (at - begun) / 1000;
    begin(null);
    if (seconds > 1 && metres > 0) set((n) => ({ ...n, seconds: [...n.seconds, Math.round(seconds * 100) / 100], when: [...n.when, new Date().toISOString()] }));
  };
  const table = () => {
    const lines = ["time_utc,metres,seconds,speed_kmh", ...notes.seconds.map((s, i) => [notes.when[i], metres, s, speeds[i].toFixed(1)].join(","))];
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
    link.download = "flyover-ground-check.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  };

  return (
    <section className="band" style={{ overflow: "clip" }}>
      <div style={{ position: "absolute", inset: "auto 0 -300px", height: 520, opacity: 0.55 }}><Glow /></div>
      <div className="wrap two top" style={{ position: "relative" }}>
        <Head as="h1" left tag="Ground check" title="Your phone as a|*speed gun*">
          <p>No speed gun at hand? Two fixed marks and a thumb are enough. One truck is off by a few km/h, but the average of {ENOUGH} trucks is not.</p>
          <ol className="steps" style={{ marginTop: 18 }}>
            <li>Stand on a foot overbridge or behind the barrier, never on the road, and not alone. Best between 10 and 11 in the morning, when the satellite flies over.</li>
            <li>Choose two marks on the road itself, 150 to 300 metres apart: the shadow of the bridge you stand on, a joint, a painted line, the foot of a pole. Measure the distance on the phone map.</li>
            <li>Watch the front wheels pass the marks. Take every truck and bus that drives freely, slow or fast.</li>
          </ol>
        </Head>
        <Rise i={1}>
          <div className="card pad form">
            <div className="field"><label htmlFor="metres">Distance between the two marks, metres</label><input id="metres" inputMode="decimal" value={notes.metres} onChange={(e) => set({ ...notes, metres: e.target.value.replace(/[^\d.]/g, "") })} /></div>
            <button type="button" className="btn" onClick={press} disabled={!metres} style={{ minHeight: 132, fontSize: "1.35rem", touchAction: "manipulation", width: "100%", background: begun === null ? undefined : "var(--after)", color: begun === null ? undefined : "#160a03" }}>
              {begun === null ? "Truck at the first mark" : `Truck at the second mark, ${((now - begun) / 1000).toFixed(1)} s`}
            </button>
            <div className="row" style={{ gap: "0 28px", minHeight: 44 }} aria-live="polite">
              {begun !== null ? <button type="button" className="plain" onClick={() => begin(null)}>Lost it, start again</button>
                : last !== undefined ? <><span>Last one: <strong className="num">{whole(last)} km/h</strong>{last < SLOWEST || last > FASTEST ? ", not counted" : ""}</span><button type="button" className="plain" onClick={() => set((n) => ({ ...n, seconds: n.seconds.slice(0, -1), when: n.when.slice(0, -1) }))}>Remove it</button></>
                  : <span className="soft">Press once when the front of the truck passes the first mark, and again at the second.</span>}
            </div>
            <dl className="facts" style={{ gridTemplateColumns: "repeat(2, minmax(0, 1fr))" }}>
              <div><dt>Trucks and buses</dt><dd>{counted.length}{counted.length < ENOUGH && ` of ${ENOUGH}`}</dd></div>
              <div><dt>Average here</dt><dd>{counted.length < 5 ? "after 5 trucks" : `${whole(average)} km/h, ±${Math.max(1, Math.round(range))}`}</dd></div>
            </dl>
            <div className="field"><label htmlFor="satellite">Trucks and buses on this road by FLYOVER, km/h</label><input id="satellite" inputMode="decimal" value={notes.satellite} placeholder="for example 58" onChange={(e) => set({ ...notes, satellite: e.target.value.replace(/[^\d.]/g, "") })} />
              <small>Not known yet? <Link to="/check">Check this road</Link>, it takes a few seconds.</small></div>
            {satellite > 0 && counted.length >= ENOUGH && (
              <p className="note" style={{ margin: 0 }}><strong>{apart <= 5 ? `They agree, ${apart.toFixed(1)} km/h apart.` : `They are ${apart.toFixed(1)} km/h apart.`}</strong> {apart <= 5 ? "That is within the 5 km/h that a pilot asks for." : "That is more than the 5 km/h that a pilot allows. Try another hour, or look for a queue, a hill or a toll gate near by."}</p>
            )}
            {notes.seconds.length > 0 && <div className="row" style={{ gap: "0 28px" }}><button type="button" className="plain" onClick={table}>Download all as a table</button><button type="button" className="plain" onClick={() => { if (confirm("Delete all times and start over?")) set({ ...EMPTY, metres: notes.metres }); }}>Start over</button></div>}
          </div>
        </Rise>
      </div>
      <div className="wrap" style={{ position: "relative", paddingTop: 30 }}><div className="row"><Link to="/pilot" className="btn ghost">Back to the pilot<Arrow /></Link></div></div>
    </section>
  );
}
