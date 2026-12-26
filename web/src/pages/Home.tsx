import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { Asks } from "../components/Asks";
import { Bento } from "../components/Bento";
import { Chip, sheetSize } from "../components/Chip";
import { Problem, Waiting } from "../components/Frame";
import { MapAndList } from "../components/India";
import { NightChart, type Night } from "../components/Night";
import { Opening, type OpeningPhoto } from "../components/Opening";
import { Glow, Stars } from "../components/Sky";
import { Swarm, type Group } from "../components/Swarm";
import { ThreeDots } from "../components/ThreeDots";
import { Arrow, Count, Head, Ring, Rise, Title } from "../components/Type";
import { Unroll } from "../components/Unroll";
import { Call, type Settled } from "../components/Verdict";
import { slowedBy, Witnesses } from "../components/Witness";
import { Worth } from "../components/Worth";
import { livedIn, useData, type India, type Proofs, type Road, type RoadRow, type Villages } from "../lib/data";
import { whole } from "../lib/format";
import { useSeen } from "../lib/motion";
import { Link, useTitle } from "../lib/route";

export function groupsOf(road: Road): Group[] {
  return (road.periods ?? []).map((p) => ({
    label: p.label,
    note: `${p.days} clear days`,
    items: road.vehicles.day.map((d, i) => [road.scenes[d].time.slice(0, 10), i] as const).filter(([date]) => date >= p.start && date <= p.end).map(([, i]) => i),
    average: p.average, low: p.low, high: p.high, after: road.change ? p.start >= road.change.date : undefined,
  }));
}

export function splitOf(road: Road) {
  if (!road.change || !road.periods) return undefined;
  const after = road.periods.filter((p) => p.end < road.change!.date).length;
  const when = new Date(road.change.date).toLocaleDateString("en-IN", { month: "long", year: "numeric" });
  return { after, text: `${road.change.what}, ${when}` };
}

export const Sides = () => (
  <ul className="key">
    <li><i style={{ "--c": "var(--before)" } as CSSProperties} />before the fix</li>
    <li><i style={{ "--c": "var(--after)" } as CSSProperties} />after the fix</li>
  </ul>
);

/** True as soon as the letters are here, so that the opening never plays in a stand-in font. */
function useLetters(): boolean {
  const [ready, set] = useState(false);
  useEffect(() => {
    let live = true;
    const go = () => { if (live) set(true); };
    const letters = Promise.all([document.fonts.load('330 60px "Figtree Variable"'), document.fonts.load('italic 400 60px "Instrument Serif"')]);
    Promise.race([letters, new Promise((done) => setTimeout(done, 900))]).then(go, go);
    return () => { live = false; };
  }, []);
  return ready;
}

/** Five of the trucks, as the satellite saw them. */
function Crew({ total }: { total: number }) {
  const road = useData<Road>("/data/roads/nh16-debra.json");
  const chips = road.state === "ready" ? road.value.clearest.map((i) => [i, road.value.vehicles.chip[i]] as const).filter(([, c]) => c >= 0).slice(0, 5) : [];
  return (
    <div className="crew">
      <ul aria-hidden="true">
        {chips.length ? chips.map(([i, c]) => <li key={i}><Chip road="nh16-debra" index={c} total={sheetSize((road as { value: Road }).value.vehicles.chip)} label="" /></li>) : Array.from({ length: 5 }, (_, i) => <li key={i} />)}
      </ul>
      <p><strong className="num">{total ? whole(total) : "Thousands of"} trucks and buses</strong><br />seen from space, one by one</p>
    </div>
  );
}

const DATA = ["Copernicus Sentinel-2", "OpenStreetMap", "ESA WorldCover", "Planetary Computer", "Fintraffic"];

function Ten() {
  const ref = useSeen<HTMLDivElement>();
  return (
    <div ref={ref}>
      <div className="ten" role="img" aria-label="Ten people. Seven of them are orange.">
        {Array.from({ length: 10 }, (_, i) => (
          <svg key={i} viewBox="0 0 24 46" className={i < 7 ? "hit" : ""} style={{ "--i": i } as CSSProperties}><path d="M12 1.5a4.6 4.6 0 1 1 0 9.2a4.6 4.6 0 0 1 0-9.2zM7 13h10a4 4 0 0 1 4 4v11.2a1.6 1.6 0 0 1-3.2 0V18.6h-.6V43a1.8 1.8 0 0 1-3.6 0V29.5h-3.2V43a1.8 1.8 0 0 1-3.6 0V18.6h-.6v9.6a1.6 1.6 0 0 1-3.2 0V17a4 4 0 0 1 4-4z" /></svg>
        ))}
      </div>
    </div>
  );
}

export function Home() {
  useTitle("");
  const photo = useData<OpeningPhoto>("/data/opening.json");
  const camera = useData<Road & { settled: Settled }>("/data/roads/mumbai-pune.json");
  const roads = useData<RoadRow[]>("/data/roads.json");
  const india = useData<India>("/data/map.json");
  const cases = useData<Record<string, Settled>>("/data/cases.json");
  const places = useData<Villages>("/data/villages.json");
  const long = useData<Road>("/data/roads/nh52-solapur.json");
  const night = useData<Night>("/data/night.json");
  const proof = useData<Proofs>("/data/proof.json");
  const lit = useLetters();
  const hero = useRef<HTMLElement>(null);
  useEffect(() => {
    const stage = hero.current?.querySelector<HTMLElement>(".stage");
    if (stage) hero.current!.style.setProperty("--drop", `${stage.offsetTop}px`);
  }, [lit]);

  const stones = long.state === "ready" ? (long.value.kilometres ?? []).filter((k) => k.average != null) : [];
  const named = [...new Set(stones.filter((k) => livedIn(k) && k.place).map((k) => k.place!))];
  const groups = useMemo(() => (camera.state === "ready" ? groupsOf(camera.value) : []), [camera]);
  const split = useMemo(() => (camera.state === "ready" ? splitOf(camera.value) : undefined), [camera]);
  const list = roads.state === "ready" ? roads.value : undefined;
  const states = list ? new Set(list.map((r) => r.state)).size : 15;
  const vehicles = list ? list.reduce((sum, r) => sum + r.count, 0) : 0;
  const who = proof.state === "ready" ? proof.value.sensors.who : undefined;
  const still = proof.state === "ready" ? slowedBy(proof.value.brakes, 0) : undefined;

  return (
    <>
      <section className={lit ? "hero lit" : "hero"} ref={hero}>
        <Stars />
        <div className="fly" aria-hidden="true" />
        <div className="wrap hero-in">
          <Rise><Crew total={vehicles} /></Rise>
          {lit ? <Title as="h1" text="India has thousands of *flyovers.*|This one is *786 km* up." /> : <h1 style={{ visibility: "hidden" }}>India has thousands of flyovers.<br />This one is 786 km up.</h1>}
          <Rise as="p" className="lead" i={6}>
            FLYOVER reads how fast trucks and buses drive from free satellite photos, old and new, and shows whether a road-safety fix worked.
          </Rise>
          <Rise i={9} className="row mid"><Ring to="/roads/mumbai-pune">See a real verdict<Arrow /></Ring><Link to="/check" className="btn ghost" style={{ minHeight: 56, padding: "0 28px" }}>Check any highway</Link></Rise>
        </div>
        <Opening photo={photo.state === "ready" ? photo.value : undefined} roads={list} lit={lit} />
        <div className="wrap open-data">
          <p>Built only on free and open data</p>
          <ul>{DATA.map((name, i) => <Rise as="li" key={name} i={i}>{name}</Rise>)}</ul>
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="The problem" title="Speed is behind *seven in ten*|road deaths in India">
            <p>So a camera goes up, or bars are painted across the road, and the money is spent. But speeds are rarely measured before and after. Nobody can say which fix works.</p>
          </Head>
          <Ten />
          <div className="three" style={{ marginTop: "clamp(30px, 4vw, 52px)" }}>
            <Rise><div className="card point"><p className="big" style={{ margin: 0, color: "var(--ink)" }}><Count to={130134} /></p><p>people died in crashes linked to speeding in 2025. That is 70% of all road deaths.</p></div></Rise>
            <Rise i={1}><div className="card point"><p className="big" style={{ margin: 0, color: "var(--ink)" }}>1 in 4</p><p>of all who died were struck by a truck or a bus. Those are the vehicles FLYOVER sees.</p></div></Rise>
            <Rise i={2}><div className="card point"><p className="big" style={{ margin: 0, color: "var(--ink)" }}>10 deaths</p><p>or 5 serious crashes in three years make a place an official black spot. Speed shows up long before.</p></div></Rise>
          </div>
          <p className="soft small" style={{ marginTop: 20 }}>Source: Road Accidents in India 2025, Ministry of Road Transport and Highways.</p>
        </div>
      </section>

      <section className="band">
        <div className="wrap two wide-right">
          <Head left tag="How it works" title="A moving truck leaves *three dots*">
            <p>The satellite does not take its blue, green and red photos at the same moment. One second passes between blue and red.</p>
            <p>A parked truck looks normal. A moving truck is caught in three places, and the gap between the dots is its speed.</p>
          </Head>
          <Rise i={1}><ThreeDots /></Rise>
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="Product" title="One satellite,|*four answers*"><p>For the people who decide about a road: highway authorities, district task forces and researchers.</p></Head>
          {camera.state === "ready" && long.state === "ready" ? <Bento camera={camera.value} groups={groups} long={long.value} /> : <Waiting height={860} />}
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="A real case" title="The cameras went up.|The trucks *did not slow down.*">
            <p>
              Speed cameras started on the Mumbai–Pune Expressway in July 2024, in a project of more than ₹100 crore. Fines of ₹470 crore followed in the first year.
              We found no published speeds from before. The satellite had them.
            </p>
          </Head>
          {camera.state === "ready" && (
            <Rise>
              <div className="card pad">
                <div className="plot-top"><p className="soft">Every dot is one real truck or bus on 17 km of the expressway, late in the morning, October to May.</p><Sides /></div>
                <Swarm road={camera.value} groups={groups} split={split} />
              </div>
            </Rise>
          )}
          {camera.state === "loading" && <Waiting height={640} />}
          {camera.state === "error" && <Problem message={camera.message} />}
          {camera.state === "ready" && camera.value.settled && <Call settled={camera.value.settled} />}
          <div className="row gap-l"><Link to="/roads/mumbai-pune" className="btn">Open the full case<Arrow /></Link></div>
          {cases.state === "ready" && cases.value["bengaluru-mysuru"]?.answer === "no change" && (
            <div className="again">
              <Call settled={cases.value["bengaluru-mysuru"]} title="Bengaluru–Mysuru:|*no change* either" lead="More than 60 cameras started on that expressway in the same month." />
              <div className="row gap-l"><Link to="/roads/bengaluru-mysuru" className="btn ghost">Open the second case<Arrow /></Link></div>
            </div>
          )}
        </div>
      </section>

      <section className="band" style={{ paddingBottom: 0 }}>
        <div className="wrap">
          <Head tag="The next fix" title="A highway, *unrolled.*|Every kilometre has its speed.">
            <p>
              NH-52 near Solapur.
              {stones.length > 0 && ` Trucks average ${whole(Math.min(...stones.map((k) => k.average!)))} to ${whole(Math.max(...stones.map((k) => k.average!)))} km/h on every kilometre${named.length ? `, also beside the houses of ${named.join(" and ")}` : ""}.`}
              {places.state === "ready" && ` It is the same elsewhere: over ${places.value.villages} villages on ${places.value.roads} National Highways they drive ${whole(places.value.between_houses.average)} between the houses and ${whole(places.value.open_road.average)} on open road.`}
            </p>
          </Head>
        </div>
        {long.state === "ready" ? <Unroll road={long.value} from={3.1} /> : <div style={{ height: 420 }} />}
        <div className="wrap" style={{ paddingTop: 14 }}>
          <div className="row"><Link to="/roads/nh52-solapur" className="btn">Open this road<Arrow /></Link><Link to="/roads/nh52-solapur/brief" className="btn ghost">Make a one-page brief</Link></div>
        </div>
      </section>

      <section className="band">
        <div className="wrap two">
          <Head left tag="Impact" title="What is|*one km/h* worth?">
            <p>Speed is the earliest honest sign that a fix saves lives. Nobody has to wait three years for the death figures.</p>
            <p>If all trucks and buses in India drove just 1% slower, about 1,800 fewer people would die each year.</p>
          </Head>
          <Rise i={1}><Worth from={places.state === "ready" ? places.value.between_houses.average : 58} /></Rise>
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="Proof" title="Don’t take our word.|Ask *six witnesses.*"><p>We tried to prove ourselves wrong. All of these tests can be run again from the code.</p></Head>
          {proof.state === "ready" ? <Witnesses proof={proof.value} /> : <Waiting height={520} />}
          <div className="row mid gap-l"><Link to="/proof" className="btn">See every test, and what failed<Arrow /></Link></div>
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="Coverage" title="From Kutch to Assam,|strip by *strip*">
            <p>The satellite photographs India in strips 290 km wide and comes back every few days. {vehicles ? whole(vehicles) : "Thousands of"} trucks and buses measured so far, in {states} states.</p>
          </Head>
          {list && india.state === "ready" ? <MapAndList shape={india.value} roads={list} few={9} /> : <Waiting height={720} />}
        </div>
      </section>

      <section className="band">
        <div className="wrap two turned">
          <Rise><div className="card pad">{night.state === "ready" ? <NightChart night={night.value} /> : <div style={{ height: 380 }} />}</div></Rise>
          <Head left tag="Still in testing" title="A second eye|*for the dark*">
            <p>Photos need sun and a clear sky. Radar satellites do not. They cross India at about 6 in the morning and 6 in the evening, and see through night, cloud and rain.</p>
            <p>On average over {night.state === "ready" ? night.value.roads : 17} highways, the radar finds trucks at 35 to 55 km/h. It cannot yet judge a single road, so no verdict uses it.</p>
          </Head>
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="Questions" title="What engineers|*ask first*" />
          <Asks items={[
            { ask: "Does it see cars and motorcycles?", say: `Hardly. One pixel is 10 metres wide, so motorcycles are invisible and most cars are too faint. A bright car can be seen, but such cars mostly drive faster than any truck. Finds above 100 km/h are therefore left out.${who ? ` Checked against Finnish road sensors, ${Math.round(who.trucks.cars * 100)} in 100 of the others were cars. In India, where cars drive slower, it may be a few more.` : ""}` },
            { ask: "Can it fine a driver or follow a person?", say: "No. No number plate, no face and no person can be seen. It only gives averages for a road." },
            { ask: "How sure is a verdict?", say: `Every verdict is measured six times with other settings, and at least five of the six must agree before it says slower or faster.${still ? ` On ${still.tries} random splits of days, when nothing had happened, it raised ${still.slower + still.faster || "no"} false ${still.slower + still.faster === 1 ? "alarm" : "alarms"}.` : ""}` },
            { ask: "How long until there is an answer?", say: "For a fix from the past, minutes: the photos already exist, back to 2018. For a new fix, a long and busy road needs one dry season. One single kilometre needs 60 to 100 clear photos, so it helps to judge many places with the same fix together." },
            { ask: "Why not speed guns or phone data?", say: "Both are good, from the day you start. Neither can go back to the time before the fix. Phone data comes mostly from cars and two-wheelers, and does not show the trucks by themselves." },
            { ask: "What does it cost?", say: "The photos are free, nothing is installed on the road, and an ordinary laptop is enough. 1,000 km of highway take about 3 hours and 27 GB of internet." },
            { ask: "Does it slow anyone down by itself?", say: "No. It measures. Somebody still has to paint the bars, build the hump and move the sign. FLYOVER shows where, and then checks whether it worked." },
          ]} />
        </div>
      </section>

      <section className="last">
        <Glow />
        <div className="wrap">
          <Title text="Pick a highway.|See what *really* changed." />
          <div className="row mid"><Ring to="/check">Check any highway<Arrow /></Ring><Link to="/pilot" className="btn ghost" style={{ minHeight: 56, padding: "0 28px" }}>Plan a pilot</Link></div>
        </div>
      </section>
    </>
  );
}
