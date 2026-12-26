import { Problem, Waiting } from "../components/Frame";
import { Arrow, Head } from "../components/Type";
import { bySpeed, livedIn, useData } from "../lib/data";
import { day, whole } from "../lib/format";
import { Link, useTitle } from "../lib/route";
import type { FullRoad } from "./RoadPage";

/** Chance that an adult on foot dies when hit by the front of a car (Rosén and Sander 2009). A truck is worse. */
const chanceOfDeath = (kmh: number) => 1 / (1 + Math.exp(6.9 - 0.09 * kmh));
/** Metres a loaded truck needs to stop: two seconds to react, then steady braking at 4.5 m/s² on dry road. */
const stopping = (kmh: number) => { const v = kmh / 3.6; return v * 2 + (v * v) / 9; };

/** One page that an officer can print and take to the meeting. */
export function Brief({ id }: { id: string }) {
  const loaded = useData<FullRoad>(`/data/roads/${id}.json`);
  useTitle("Brief");
  if (loaded.state === "loading") return <div className="wrap band"><Waiting height={700} /></div>;
  if (loaded.state === "error") return <div className="wrap band"><Problem message={loaded.message} /></div>;
  const road = loaded.value;
  const spots = road.fenced ? [] : (road.kilometres ?? []).filter(livedIn).sort(bySpeed).slice(0, 3);
  if (!spots.length) {
    return (
      <section className="band"><div className="wrap">
        <Head as="h1" tag="Brief" title="No brief for this road *yet*">
          <p>{road.fenced ? "This road is fenced off, so no houses stand directly beside it." : "No kilometre with houses beside it has enough vehicles for an average. More photos will help."}</p>
        </Head>
        <div className="row mid"><Link to={`/roads/${road.id}`} className="btn">Back to the road<Arrow /></Link></div>
      </div></section>
    );
  }
  const worst = spots[0];
  const speed = worst.average!;
  const target = 50;
  const perDay = Math.max(worst.vehicles, 1) / road.scenes.length;
  const days = Math.max(12, Math.ceil(60 / perDay));
  const months = Math.max(2, Math.round(days / 6));
  const soon = Math.max(2, Math.round(days / 10 / 6));
  const place = worst.place || road.name.split(",")[0];
  return (
    <div className="desk wrap">
      <div className="row mid no-print">
        <button className="btn" onClick={() => window.print()}>Print or save as PDF</button>
        <Link to={`/roads/${road.id}`} className="btn ghost">Back to the road</Link>
      </div>
      <article className="paper brief">
      <p><strong>For the District Highway Safety Task Force</strong></p>
      <h1 style={{ marginTop: 10 }}>Trucks average {whole(speed)} km/h beside the houses at {place}</h1>
      <p className="soft" style={{ marginTop: 14 }}>{road.ref}, {road.state}. Made on {day(new Date().toISOString(), true)} from {road.scenes.length} satellite photos.</p>
      <h3>Where</h3>
      <div className="wide"><table className="ways">
        <thead><tr><th scope="col">Kilometre</th><th scope="col">Middle of it</th><th scope="col">Houses beside</th><th scope="col">Vehicles</th><th scope="col">Average</th><th scope="col">Likely range</th></tr></thead>
        <tbody>{spots.map((k) => (
          <tr key={k.km}><td>{k.km + 1}{k.place ? `, ${k.place}` : ""}</td><td className="mono"><a href={`https://www.openstreetmap.org/?mlat=${k.lat}&mlon=${k.lon}#map=16/${k.lat}/${k.lon}`} target="_blank" rel="noreferrer">{k.lat.toFixed(4)}, {k.lon.toFixed(4)}</a></td><td>{Math.round((k.houses ?? 0) * 100)}%</td><td>{k.vehicles}</td><td>{whole(k.average)} km/h</td><td>{k.low == null ? "–" : `${whole(k.low)} to ${whole(k.high)}`}</td></tr>
        ))}</tbody>
      </table></div>
      <h3>Why it matters</h3>
      <p style={{ marginTop: 8 }}>
        At {whole(speed)} km/h a loaded truck needs about {Math.round(stopping(speed))} metres to stop. At {target} km/h it needs {Math.round(stopping(target))}.
        A person hit by a car at {whole(speed)} km/h dies in about {Math.round(chanceOfDeath(speed) * 100)} of 100 cases, and a truck is worse. At {target} km/h it is about {Math.round(chanceOfDeath(target) * 100)} of 100.
      </p>
      <h3>What to do</h3>
      <ol className="steps">
        <li>Stand at the spot for one hour with a speed gun, on a clear day between 10 and 11 am. Confirm what the satellite saw.</li>
        <li>Warn and slow the traffic before the first house on each side: retro-reflective warning signs, a lower speed limit and transverse bar markings. In April 2026 the Supreme Court ordered these at every National Highway black spot. The Indian Roads Congress describes the layouts in IRC:99-2018.</li>
        <li>Write down the date on which the work was finished.</li>
        <li>Enter that date in FLYOVER. One kilometre alone needs about {days} clear days, or {months} months, for a first answer. Give the same fix to ten such places and check them together, and it needs about {soon} months.</li>
      </ol>
      <h3>How sure this is</h3>
      <p style={{ marginTop: 8 }}>
        This is a screening result from photos taken between 10 and 11 am. It covers trucks, buses and other large vehicles only. It has not been checked on the ground, which is why step one comes first.
      </p>
      </article>
    </div>
  );
}
