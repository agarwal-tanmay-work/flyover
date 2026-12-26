import { useMemo } from "react";
import { Chip, sheetSize } from "../components/Chip";
import { Waiting } from "../components/Frame";
import { Glow } from "../components/Sky";
import { Swarm, type Group } from "../components/Swarm";
import { Arrow, Head, Rise } from "../components/Type";
import { Unroll } from "../components/Unroll";
import { Call, Six, type Settled } from "../components/Verdict";
import { Worth } from "../components/Worth";
import { Years } from "../components/Years";
import { bySpeed, livedIn, useData, type Road } from "../lib/data";
import { clock, day, flyoverText, officialPhoto, whole } from "../lib/format";
import { Link, useTitle } from "../lib/route";
import { groupsOf, Sides, splitOf } from "./Home";

export type FullRoad = Road & { settled?: Settled; sides: string[] };

/** "Tamalwadi, near Solapur": the part after the comma, or the last word, is set in the serif. */
const named = (name: string) => {
  const [first, ...rest] = name.split(", ");
  if (rest.length) return `${first},|*${rest.join(", ")}*`;
  const words = name.split(" ");
  return words.length > 1 ? `${words.slice(0, -1).join(" ")} *${words.at(-1)}*` : name;
};

/** Everything measured on this road, one line per vehicle, for a spreadsheet. */
function saveTable(road: FullRoad) {
  const v = road.vehicles;
  const lines = ["date_time_utc,direction,km,latitude,longitude,speed_kmh,strength,photo_id"];
  v.speed.forEach((speed, i) => {
    const scene = road.scenes[v.day[i]];
    lines.push([scene.time, road.sides[v.side[i]], v.km[i], v.lat[i], v.lon[i], speed, v.score[i], scene.id].join(","));
  });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" }));
  link.download = `flyover-${road.id}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
}

export function RoadPage({ id }: { id: string }) {
  const road = useData<FullRoad>(`/data/roads/${id}.json`);
  useTitle(road.state === "ready" ? road.value.name : "Road");
  if (road.state === "loading") return <div className="wrap band"><Waiting height={620} /></div>;
  if (road.state === "error") {
    return (
      <section className="band"><div className="wrap">
        <Head as="h1" tag="Roads" title="This road is *not measured* yet"><p>We have no saved measurement under this address.</p></Head>
        <div className="row mid"><Link to="/check" className="btn">Check it yourself<Arrow /></Link><Link to="/roads" className="btn ghost">See all roads</Link></div>
      </div></section>
    );
  }
  return <RoadView road={road.value} />;
}

export function RoadView({ road }: { road: FullRoad }) {
  const seasons = Boolean(road.periods?.length);
  const groups = useMemo<Group[]>(() => {
    if (seasons) return groupsOf(road);
    return road.sides.map((name, side) => ({
      label: name, note: `${road.vehicles.side.filter((s) => s === side).length} vehicles`,
      items: road.vehicles.side.map((s, i) => [s, i]).filter(([s]) => s === side).map(([, i]) => i),
      average: null, low: null, high: null,
    }));
  }, [road, seasons]);
  const split = useMemo(() => splitOf(road), [road]);
  const v = road.vehicles;
  const total = useMemo(() => sheetSize(v.chip), [v]);
  const clearest = road.clearest;
  const dates = road.scenes.map((s) => s.time.slice(0, 10));
  const last = road.scenes.at(-1)?.time ?? "";
  const judged = (road.kilometres ?? []).filter((k) => k.average != null).length;
  const next = flyoverText(road.next);
  const where = [road.ref !== "MPE" && road.ref !== road.name ? road.ref : "Expressway", road.state === "India" ? "" : road.state].filter(Boolean).join(", ");

  return (
    <>
      <section className="band" style={{ overflow: "clip", paddingBottom: "clamp(40px, 5vw, 70px)" }}>
        <div style={{ position: "absolute", inset: "-260px 0 auto", height: 460, opacity: 0.62 }}><Glow /></div>
        <div className="wrap" style={{ position: "relative" }}>
          <Head as="h1" tag={where} title={named(road.name)}><p>{road.km[0].toFixed(0)} km in both directions, read from {road.scenes.length} satellite photos.</p></Head>
          <Rise i={2}>
            <dl className="facts">
              <div><dt>Trucks and buses, average</dt><dd>{road.average == null ? "too few vehicles" : `${whole(road.average)} km/h`}</dd></div>
              <div><dt>All moving traffic</dt><dd>{road.everyone ? `${whole(road.everyone)} km/h` : "too little traffic"}</dd></div>
              <div><dt>Vehicles measured</dt><dd>{whole(road.count)}</dd></div>
              <div><dt>Clear days used</dt><dd>{road.scenes.length}</dd></div>
              {next && <div><dt>Next flyover</dt><dd>{next}</dd></div>}
            </dl>
          </Rise>
        </div>
      </section>

      {road.change && road.settled && road.verdict ? (
        <section className="band">
          <div className="wrap">
            <Head tag="Verdict" title="Did it *work?*">
              <p>{road.change.what} {road.change.when ?? `on ${day(road.change.date, true)}`}. Every dot is one real vehicle{road.change.months ? `, ${road.change.months} only, so that seasons match` : ""}.</p>
            </Head>
            <Rise>
              <div className="card pad">
                <div className="plot-top"><p className="soft">Point at a dot, or touch it, to see its photo.</p><Sides /></div>
                <Swarm road={road} groups={groups} split={split} />
              </div>
            </Rise>
            <Call settled={road.settled} verdict={road.verdict} />
            {road.change.note && <p className="soft measure" style={{ marginTop: 30 }}>{road.change.note}</p>}
          </div>
        </section>
      ) : (
        <section className="band">
          <div className="wrap">
            <Head tag="Traffic" title="Every vehicle,|*by its speed*"><p>Point at a dot, or touch it, to see the photo it came from. Height is speed in km/h.</p></Head>
            <Rise><div className="card pad"><Swarm road={road} groups={groups} /></div></Rise>
          </div>
        </section>
      )}

      {road.settled && (
        <section className="band">
          <div className="wrap two wide-right">
            <Head left tag="How sure" title="Six ways,|*one answer*">
              <p>One lucky setting must not decide. So every verdict is measured six times, with other limits and another background, and it only counts when nearly all agree.</p>
              {road.fake && <p>We also split the clear days of this road at random {road.fake.tries} times, as if something had been fixed. The method raised {road.fake.false_alarms ? `${road.fake.false_alarms} false ${road.fake.false_alarms > 1 ? "alarms" : "alarm"}` : "no false alarm"}.</p>}
            </Head>
            <Rise i={1}><div className="card pad"><Six settled={road.settled} /></div></Rise>
          </div>
        </section>
      )}

      {road.strip && (
        <section className="band" style={{ paddingBottom: 0 }}>
          <div className="wrap">
            <Head tag="The road" title="The highway, *unrolled*">
              <p>{road.sides[0]}, left to right. Each stroke is a vehicle where it was seen. Longer strokes are faster.{judged > 0 && " Every milestone shows the average speed on its kilometre, both directions together."}</p>
            </Head>
          </div>
          <Unroll road={road} />
        </section>
      )}

      {judged >= 3 && <EveryKilometre road={road} />}

      {road.average != null && (
        <section className="band">
          <div className="wrap two">
            <Head left tag="Impact" title="What would it *be worth?*">
              <p>Move the slider to the slow-down you are aiming for. Enter the deaths on this road from the police records, and see what is at stake.</p>
              <p>After the fix, FLYOVER shows which slow-down was really reached.</p>
            </Head>
            <Rise i={1}><Worth from={road.everyone ?? road.average} ask /></Rise>
          </div>
        </section>
      )}

      {clearest.length > 0 && (
        <section className="band">
          <div className="wrap">
            <Head tag="Photos" title="The *clearest* vehicles">
              <p>Each square is 190 metres of road. The ground is dimmed so that the vehicle stands out. Open one to see the untouched photo in the European Space Agency’s own viewer.</p>
            </Head>
            <Rise>
              <div className="gallery">
                {clearest.map((i) => (
                  <a key={i} href={officialPhoto(v.lat[i], v.lon[i], road.scenes[v.day[i]].time)} target="_blank" rel="noreferrer">
                    <span className="frame"><Chip road={road.id} index={v.chip[i]} total={total} label={`Vehicle at ${Math.round(v.speed[i])} km/h`} /></span>
                    <span><strong className="num">{Math.round(v.speed[i])} km/h</strong><span>{day(road.scenes[v.day[i]].time)}</span></span>
                  </a>
                ))}
              </div>
            </Rise>
          </div>
        </section>
      )}

      <section className="band">
        <div className="wrap">
          <Head tag="Evidence" title={`All *${road.scenes.length} photos*`}>
            <p>Always at about {clock(last)}. {whole(road.looked)} km of clear road looked at in all. {road.mistakes.km.length} finds seemed to drive the wrong way. Those are nearly always mistakes, so the same number is taken out of the averages.{road.too_fast > 0 && ` ${whole(road.too_fast)} finds were faster than 100 km/h. Those are mostly cars, so they are left out.`}</p>
          </Head>
          <Years dates={dates} fix={road.change?.date} what={road.change?.what} />
          <div className="row gap-l" style={{ alignItems: "flex-start" }}>
            <button className="btn ghost" onClick={() => saveTable(road)}>Download all vehicles as a table</button>
            <details style={{ flex: "1 1 320px", minWidth: 0 }}>
              <summary style={{ cursor: "pointer", fontWeight: 520, padding: "13px 6px" }}>Show the dates</summary>
              <p className="mono soft" style={{ marginTop: 10, lineHeight: 1.9 }}>{dates.join("  ")}</p>
            </details>
          </div>
        </div>
      </section>
    </>
  );
}

function EveryKilometre({ road }: { road: FullRoad }) {
  const rows = road.kilometres ?? [];
  const spot = road.fenced ? undefined : rows.filter(livedIn).sort(bySpeed)[0];
  return (
    <section className="band">
      <div className="wrap two wide-right top">
        <div>
          <Head left tag="The next fix" title="Kilometre by *kilometre*">
            {spot
              ? <p>Houses stand beside the road on kilometre {spot.km + 1}{spot.place ? `, at ${spot.place}` : ""}, and trucks average {whole(spot.average)} km/h there. That is the place to look at first.</p>
              : <p>{road.fenced ? "This road is fenced off, so houses beside it matter less." : "No kilometre with many houses has enough vehicles for an average yet."}</p>}
            <p className="small">A kilometre needs at least 20 vehicles. The likely range shows how far chance alone could move the average. The first place is chosen by the lower end of that range.</p>
          </Head>
          {spot && <div className="row gap"><Link to={`/roads/${road.id}/brief`} className="btn">Make a one-page brief<Arrow /></Link></div>}
        </div>
        <Rise i={1}>
          <div className="card pad">
            <table className="ways">
              <thead><tr><th scope="col">Kilometre</th>{!road.fenced && <th scope="col">Houses</th>}<th scope="col">Vehicles</th><th scope="col">Average</th><th scope="col" className="wideonly">Likely range</th></tr></thead>
              <tbody>
                {rows.map((k) => (
                  <tr key={k.km} className={k === spot ? "marked" : undefined}>
                    <td>{k.km + 1}{k.place ? `, ${k.place}` : ""}</td>
                    {!road.fenced && <td>{k.houses == null ? "–" : k.houses < 0.05 ? "none" : `${Math.round(k.houses * 100)}%`}</td>}
                    <td>{k.vehicles}</td>
                    <td>{k.average == null ? "too few" : `${whole(k.average)} km/h`}{k.low != null && k.high != null && <span className="under">{whole(k.low)} to {whole(k.high)}</span>}</td>
                    <td className="wideonly">{k.low == null || k.high == null ? "–" : `${whole(k.low)} to ${whole(k.high)}`}</td>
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
