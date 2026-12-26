import { Problem, Waiting } from "../components/Frame";
import { MapAndList } from "../components/India";
import { Head, Rise } from "../components/Type";
import { useData, type India, type RoadRow } from "../lib/data";
import { whole } from "../lib/format";
import { go, Link, useTitle } from "../lib/route";

export function Roads() {
  useTitle("Roads");
  const roads = useData<RoadRow[]>("/data/roads.json");
  const india = useData<India>("/data/map.json");
  return (
    <>
      <section className="band">
        <div className="wrap">
          <Head as="h1" tag="Roads" title="How fast do *trucks* drive?">
            <p>
              {roads.state === "ready"
                ? `${roads.value.length} highway stretches, ${whole(roads.value.reduce((s, r) => s + r.count, 0))} trucks and buses, measured on clear mornings. Pick one to see every vehicle and open its photo.`
                : "Loading the measured highway stretches."}
            </p>
          </Head>
          {roads.state === "error" && <Problem message={roads.message} />}
          {roads.state === "ready" && india.state === "ready" ? <MapAndList shape={india.value} roads={roads.value} /> : <Waiting height={760} />}
        </div>
      </section>
      {roads.state === "ready" && <LookFirst roads={roads.value} />}
    </>
  );
}

/** The fastest kilometres that have houses beside them, over all measured roads. */
function LookFirst({ roads }: { roads: RoadRow[] }) {
  const rows = roads.filter((r) => r.hot).sort((a, b) => (b.hot!.low ?? 0) - (a.hot!.low ?? 0)).slice(0, 6);
  if (rows.length < 2) return null;
  return (
    <section className="band">
      <div className="wrap two wide-right top">
        <Head left tag="The next fix" title="Where to *look first*">
          <p>The fastest kilometre of each road that has houses beside it. Open one for a page to print and take to the district meeting.</p>
          <p className="small">More roads join this list as more photos are read. A kilometre needs at least 20 vehicles.</p>
        </Head>
        <Rise i={1}>
          <div className="card pad">
            <table className="ways link-rows">
              <thead><tr><th scope="col">Place</th><th scope="col">Houses beside</th><th scope="col">Vehicles</th><th scope="col">Average</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} onClick={() => go(`/roads/${r.id}/brief`)}>
                    <td><Link to={`/roads/${r.id}/brief`} onClick={(e) => e.stopPropagation()}><strong>{r.hot!.place || r.name.split(",")[0]}</strong></Link><br /><span className="soft">{r.ref}, km {r.hot!.km + 1}, {r.state}</span></td>
                    <td>{Math.round(r.hot!.houses * 100)}%</td>
                    <td>{r.hot!.vehicles}</td>
                    <td><strong>{whole(r.hot!.average)} km/h</strong>{r.hot!.low != null && <><br /><span className="soft">{whole(r.hot!.low)} to {whole(r.hot!.high)}</span></>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Rise>
      </div>
    </section>
  );
}
