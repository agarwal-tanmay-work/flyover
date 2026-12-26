import type { CSSProperties, ReactNode } from "react";
import { Waiting, Problem } from "../components/Frame";
import { NightChart, type Night } from "../components/Night";
import { Glow } from "../components/Sky";
import { Arrow, Head, Ring, Rise, Title } from "../components/Type";
import { fewerAtGates, slowedBy } from "../components/Witness";
import { useData, type Proofs, type Road } from "../lib/data";
import { whole } from "../lib/format";
import { Link, useTitle } from "../lib/route";

const SOFT = "#abb0b9";
const SENSOR = "#6eaaff";
const SATELLITE = "#ff8d55";

function Sensors({ roads }: { roads: Proofs["sensors"]["roads"] }) {
  const rows = [...roads].sort((a, b) => a.sensor - b.sensor);
  const W = 640, L = 116, top = 46, step = 36, H = top + rows.length * step + 36;
  const x = (v: number) => L + ((v - 50) / 55) * (W - L - 14);
  return (
    <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={rows.map((r) => `${r.name}: sensor ${r.sensor.toFixed(0)}, satellite ${r.satellite.toFixed(0)} km/h`).join(". ")}>
      <circle cx={L + 6} cy="13" r="7" fill={SENSOR} /><text x={L + 20} y="18" fontSize="16" fill="#f4f5f7">Road sensor</text>
      <circle cx={L + 150} cy="13" r="7" fill={SATELLITE} /><text x={L + 164} y="18" fontSize="16" fill="#f4f5f7">Satellite</text>
      {[50, 60, 70, 80, 90, 100].map((v) => (
        <g key={v}><line x1={x(v)} x2={x(v)} y1={top - 8} y2={H - 32} stroke="#fff" strokeOpacity="0.09" /><text x={x(v)} y={H - 10} fontSize="15" textAnchor="middle" fill={SOFT}>{v}</text></g>
      ))}
      {rows.map((r, i) => {
        const y = top + step * (i + 0.5);
        return (
          <g key={`${r.name}${r.orbit}`}>
            <text x={L - 16} y={y + 5} fontSize="16" textAnchor="end" fill="#f4f5f7">{r.name}</text>
            <line x1={x(r.sensor)} x2={x(r.satellite)} y1={y} y2={y} stroke="#fff" strokeOpacity="0.32" strokeWidth="2.5" />
            <circle cx={x(r.sensor)} cy={y} r="8" fill={SENSOR} stroke="#0b0d10" strokeWidth="2" /><circle cx={x(r.satellite)} cy={y} r="8" fill={SATELLITE} stroke="#0b0d10" strokeWidth="2" />
          </g>
        );
      })}
    </svg>
  );
}

function Toll({ toll }: { toll: Proofs["toll"] }) {
  const W = 640, H = 350, L = 34, B = 62, T = 14, top = Math.ceil(Math.max(...toll.rate) / 10) * 10;
  const w = (W - L) / toll.rate.length;
  const y = (v: number) => T + (1 - Math.max(v, 0) / top) * (H - B - T);
  return (
    <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Fast vehicles per 100 kilometres of road. About ${Math.round(toll.open)} on open road, ${fewerAtGates(toll)} percent fewer within 300 metres of a toll gate.`}>
      <defs>
        <linearGradient id="far" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#6eaaff" /><stop offset="1" stopColor="#6eaaff" stopOpacity="0.16" /></linearGradient>
        <linearGradient id="near" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#ff8d55" /><stop offset="1" stopColor="#ff8d55" stopOpacity="0.4" /></linearGradient>
      </defs>
      {Array.from({ length: top / 10 + 1 }, (_, i) => i * 10).map((v) => <g key={v}><line x1={L} x2={W} y1={y(v)} y2={y(v)} stroke="#fff" strokeOpacity="0.09" /><text x={L - 9} y={y(v) + 5} fontSize="15" textAnchor="end" fill={SOFT}>{v}</text></g>)}
      {toll.rate.map((v, i) => {
        const cx = L + w * (i + 0.5);
        const h = Math.max(y(0) - y(v), 2);
        const near = toll.edges[i] >= -300 && toll.edges[i] < 300;
        const r = Math.min(4, h);
        return (
          <g key={i}>
            <path d={`M${cx - 11} ${y(0)}v${-(h - r)}q0 ${-r} 4 ${-r}h14q4 0 4 ${r}v${h - r}z`} fill={near ? "url(#near)" : "url(#far)"} />
            {toll.edges[i] === -100 && <g><line x1={cx} x2={cx} y1={y(0) - 12} y2={y(0) - 58} stroke="#fff" /><text x={cx} y={y(0) - 68} fontSize="16" fontWeight="560" textAnchor="middle" fill="#fff">Gate</text></g>}
          </g>
        );
      })}
      {[-1.5, -1, -0.5, 0.5, 1, 1.5].map((km) => <text key={km} x={L + ((km * 1000 + 1700) / 3400) * (W - L)} y={H - 34} fontSize="15" textAnchor="middle" fill={SOFT}>{Math.abs(km)} km</text>)}
      <text x={L + (W - L) * 0.21} y={H - 10} fontSize="15" textAnchor="middle" fill={SOFT}>before the gate</text>
      <text x={L + (W - L) * 0.79} y={H - 10} fontSize="15" textAnchor="middle" fill={SOFT}>after the gate</text>
    </svg>
  );
}

/** Two published speed gun surveys against the satellite, on one scale. */
function Guns({ guns }: { guns: Proofs["speed_gun"] }) {
  const W = 640, H = 330, L = 16, x = (v: number) => L + ((v - 50) / 30) * (W - 2 * L);
  const rows = [
    { name: "NH-16 near Debra: 85 of 100 trucks stay below", guns: [[guns.debra.gun, ""]], at: guns.debra.fast, low: guns.debra.low, high: guns.debra.high },
    { name: "Delhi to Karnal: average speed", guns: [[guns.karnal.loaded, "loaded"], [guns.karnal.empty, "empty"], [guns.karnal.buses, "buses"]], at: guns.karnal.average, low: guns.karnal.low, high: guns.karnal.high },
  ] as const;
  return (
    <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Near Debra the speed gun says ${guns.debra.gun} and the satellite ${guns.debra.fast.toFixed(0)} km/h. Between Delhi and Karnal the speed gun says ${guns.karnal.loaded.toFixed(0)} for loaded and ${guns.karnal.empty.toFixed(0)} for empty trucks, the satellite ${guns.karnal.average.toFixed(0)}.`}>
      <circle cx={L + 7} cy="13" r="7" fill={SENSOR} /><text x={L + 22} y="18" fontSize="16" fill="#f4f5f7">Speed gun</text>
      <circle cx={L + 137} cy="13" r="7" fill={SATELLITE} /><text x={L + 152} y="18" fontSize="16" fill="#f4f5f7">Satellite, with its likely range</text>
      {[50, 55, 60, 65, 70, 75, 80].map((v) => <g key={v}><line x1={x(v)} x2={x(v)} y1="44" y2={H - 32} stroke="#fff" strokeOpacity="0.09" /><text x={x(v)} y={H - 10} fontSize="15" textAnchor="middle" fill={SOFT}>{v}</text></g>)}
      {rows.map((r, i) => {
        const y = 66 + i * 122;
        return (
          <g key={r.name}>
            <text x={L} y={y} fontSize="16" fontWeight="560" fill="#f4f5f7">{r.name}</text>
            {r.guns.map(([v, what]) => <g key={v}><circle cx={x(v)} cy={y + 28} r="8" fill={SENSOR} stroke="#0b0d10" strokeWidth="2" />{what && <text x={x(v) + 14} y={y + 33} fontSize="15" fill={SOFT}>{what}</text>}</g>)}
            <line x1={x(r.low)} x2={x(r.high)} y1={y + 62} y2={y + 62} stroke={SATELLITE} strokeOpacity="0.5" strokeWidth="5" strokeLinecap="round" /><circle cx={x(r.at)} cy={y + 62} r="8" fill={SATELLITE} stroke="#0b0d10" strokeWidth="2" />
          </g>
        );
      })}
    </svg>
  );
}

/** What was really taken off against what was measured: one dot for each road, a line for "exactly right". */
function Brakes({ brakes }: { brakes: Proofs["brakes"] }) {
  const W = 640, H = 420, L = 62, B = 58, T = 16, top = 10;
  const x = (v: number) => L + ((v + 1) / (top + 1)) * (W - L - 14);
  const y = (v: number) => T + (1 - (v + 1) / (top + 1)) * (H - T - B);
  const steps = [...new Set(brakes.map((r) => r.slowed))];
  return (
    <svg className="chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={steps.map((s) => `Traffic slower by ${s} km/h, measured ${slowedBy(brakes, s).measured.toFixed(1)}`).join(". ")}>
      {[0, 2, 4, 6, 8, 10].map((v) => <g key={v}><line x1={L} x2={W - 14} y1={y(v)} y2={y(v)} stroke="#fff" strokeOpacity="0.09" /><text x={L - 12} y={y(v) + 5} fontSize="15" textAnchor="end" fill={SOFT}>{v}</text></g>)}
      <line x1={x(-0.6)} y1={y(-0.6)} x2={x(9.4)} y2={y(9.4)} stroke="#fff" strokeOpacity="0.4" strokeWidth="2" strokeDasharray="6 7" />
      <text x={x(8.9)} y={y(9.75)} fontSize="15" textAnchor="end" fill={SOFT}>exactly right</text>
      {steps.map((s) => <text key={s} x={x(s)} y={H - B + 28} fontSize="16" textAnchor="middle" fill="#f4f5f7">{s}</text>)}
      {brakes.map((r) => <circle key={`${r.road}${r.slowed}`} cx={x(r.slowed) + (brakes.filter((o) => o.slowed === r.slowed).indexOf(r) - 2.5) * 9} cy={y(-r.measured)} r="6" fill={SATELLITE} fillOpacity="0.85" stroke="#0b0d10" strokeWidth="1.5" />)}
      {steps.map((s) => { const m = slowedBy(brakes, s).measured; return <line key={s} x1={x(s) - 34} x2={x(s) + 34} y1={y(m)} y2={y(m)} stroke="#fff" strokeWidth="3" strokeLinecap="round" />; })}
      <text x={L + (W - L) / 2} y={H - 4} fontSize="15" textAnchor="middle" fill={SOFT}>all traffic made slower by, km/h</text>
      <text transform={`translate(15 ${T + (H - T - B) / 2}) rotate(-90)`} fontSize="15" textAnchor="middle" fill={SOFT}>slow-down measured, km/h</text>
    </svg>
  );
}

function Test({ tag, title, children, figure, flip = false }: { tag: string; title: string; children: ReactNode; figure: ReactNode; flip?: boolean }) {
  const words = <Head left tag={tag} title={title}>{children}</Head>;
  const picture = <Rise i={1}><div className="card pad wide">{figure}</div></Rise>;
  return <section className="band"><div className={flip ? "wrap two turned" : "wrap two"}>{flip ? <>{picture}{words}</> : <>{words}{picture}</>}</div></section>;
}

export function Proof() {
  useTitle("Proof");
  const proof = useData<Proofs>("/data/proof.json");
  const night = useData<Night>("/data/night.json");
  const camera = useData<Road>("/data/roads/mumbai-pune.json");
  if (proof.state === "loading") return <div className="wrap band"><Waiting height={700} /></div>;
  if (proof.state === "error") return <div className="wrap band"><Problem message={proof.message} /></div>;
  const { sensors, toll, direction, planted, brakes, satellites, speed_gun: guns, old_photos: old, radar } = proof.value;
  const west = direction.expressway.find((r) => r.predicted < 0);
  const east = direction.expressway.find((r) => r.predicted > 0);
  const t = sensors.trucks;
  const who = sensors.who;
  const five = slowedBy(brakes, 5);
  const finds = camera.state === "ready" ? camera.value.vehicles.km.length + camera.value.mistakes.km.length : 0;
  return (
    <>
      <section className="band" style={{ overflow: "clip", paddingBottom: "clamp(20px, 3vw, 40px)" }}>
        <div style={{ position: "absolute", inset: "-260px 0 auto", height: 460, opacity: 0.62 }}><Glow /></div>
        <div className="wrap" style={{ position: "relative" }}>
          <Head as="h1" tag="Proof" title="Why you can believe|*a photo from space*">
            <p>We tried to prove ourselves wrong. Here is every test, including the ones that failed. All of them can be run again from the code.</p>
          </Head>
        </div>
      </section>

      <Test tag="Road sensors, Finland" title="Checked against|*real trucks*" figure={<Sensors roads={sensors.roads} />}>
        <p>Finland publishes the speed of every vehicle that passes its road sensors. So we measured Finnish motorways from space and compared.</p>
        <p><strong>Trucks and buses drove {Math.round(who.satellite)} km/h by the satellite and {Math.round(who.sensor)} by the sensors.</strong> {t.passed} trucks passed {t.stations} motorway sensors during a flyover, and the satellite found {t.found} of them. By pure luck it would have been about {t.luck}.</p>
        <p>The chart shows all traffic together, cars included, on the {sensors.busy.count} busy checks. There the average was off by {sensors.busy.miss.toFixed(1)} km/h.</p>
      </Test>

      <Test flip tag="Speed guns, India" title="Two roads others|*measured by hand*" figure={<Guns guns={guns} />}>
        <p>Researchers have stood beside two of our roads with laser speed guns. So we compared their numbers with ours.</p>
        <p><strong>Near Debra on NH-16, 85 of 100 trucks stay below {guns.debra.gun} km/h by the speed gun and below {guns.debra.fast.toFixed(0)} by the satellite.</strong> We may read a little high there. The speed gun is from <a href="https://doi.org/10.11175/easts.15.271">IIT Kharagpur, 2024</a>. Between Delhi and Karnal, <a href="https://wctrs-society.com/wp-content/uploads/abstracts/istanbul/2165.pdf">CRRI measured</a> {guns.karnal.loaded.toFixed(0)} km/h for loaded and {guns.karnal.empty.toFixed(0)} for empty trucks in {guns.karnal.year}. The satellite reads {guns.karnal.average.toFixed(0)} today.</p>
        <p>This is not the last word. The years differ, and we count buses together with trucks. One hour with a speed gun at the same time as the satellite is step one of our pilot.</p>
      </Test>

      <Test tag="The brake test, India" title="A real slow-down|*shows, in full*" figure={<Brakes brakes={brakes} />}>
        <p>No false alarm is only half of the proof. A change that is really there must be found, and its size must be right.</p>
        <p>So we took real photos of {five.roads} Indian roads and moved the light of all traffic, just as if everybody had driven 3, 5 or 8 km/h slower. Then we asked for a verdict {whole(five.tries)} times, on random days.</p>
        <p>With 5 km/h less, FLYOVER measured {five.measured.toFixed(1)} on average. It wrongly said “no change” in only {five.same} of {five.tries} tries, and never “faster”. On quiet roads it mostly says “cannot tell yet”, as it should.</p>
      </Test>

      <Test flip tag="Toll gates, India" title="Fast trucks *vanish*|at the toll gate" figure={<Toll toll={toll} />}>
        <p>Every truck has to slow down there. So fast ones must disappear, and they do: {fewerAtGates(toll)}% fewer within 300 metres of {toll.gates} Indian toll gates.</p>
        <p>Nobody told the software where the gates are. The chart counts fast vehicles per 100 km of road looked at.</p>
      </Test>

      <Test
        tag="Planted trucks" title="Known speeds|*come back right*"
        figure={
          <table className="ways">
            <thead><tr><th scope="col">True average</th><th scope="col">Plain average</th><th scope="col">FLYOVER</th><th scope="col">Found</th></tr></thead>
            <tbody>{planted.true.map((v, i) => <tr key={v}><td>{v.toFixed(1)} km/h</td><td>{planted.plain[i].toFixed(1)}</td><td><strong>{planted.corrected[i].toFixed(1)}</strong></td><td>{Math.round((planted.found[i] / planted.planted[i]) * 100)}%</td></tr>)}</tbody>
          </table>
        }
      >
        <p>We painted {whole(planted.planted.reduce((a, b) => a + b, 0))} artificial trucks with known speeds into real photos of Indian highways and measured them like all others.</p>
        <p>A faint, slow truck looks almost parked and is easily missed. So a plain average runs too high. FLYOVER works out for every single vehicle how slowly it could have driven and still been found, and puts the missing ones back in. Astronomers count faint stars in the same way.</p>
      </Test>

      <Test
        flip tag="Old photos" title="Photos from *2018*|work too"
        figure={
          <table className="ways">
            <thead><tr><th scope="col">NH-44, Hyderabad</th><th scope="col">Photos</th><th scope="col">Right way</th><th scope="col" className="wideonly">Wrong way</th><th scope="col">Average</th></tr></thead>
            <tbody>
              {([["2018 to 2020", old.corrected.old], ["2021 to 2026", old.corrected.new]] as const).map(([name, era]) => (
                <tr key={name}><td>{name}</td><td>{era.photos}</td><td>{era.right}</td><td className="wideonly">{era.wrong}</td><td>{whole(era.average)}<span className="unit"> km/h</span></td></tr>
              ))}
            </tbody>
          </table>
        }
      >
        <p>Looking back only helps if old photos can be read. They use another brightness scale, and some sit up to {Math.round(old.furthest_off_m)} metres beside the newer ones. Fields and houses do not move, so they show how far each photo is off, and FLYOVER corrects it.</p>
        <p>On one busy highway it now finds {old.corrected.old.per_photo.toFixed(1)} trucks and buses per photo from 2018 to 2020, and {old.corrected.new.per_photo.toFixed(1)} in newer ones.</p>
      </Test>

      <section className="band">
        <div className="wrap">
          <Head tag="More checks" title="Two checks that|*India gives for free*">
            <p>And one that space gives: three satellites take turns, and on the same roads their speeds agree within {Math.max(...satellites.map((r) => Math.abs(r.difference))).toFixed(1)} km/h. So a change of satellite cannot fake a change of speed.</p>
          </Head>
          <div className="bento" style={{ alignItems: "stretch" }}>
            <Rise><div className="card pad" style={{ minHeight: 0 }}><h3>Everyone drives on the left</h3>
              <p className="soft" style={{ marginTop: 12 }}>Each carriageway has one direction. If the dots were noise, half of them would drive the wrong way.{camera.state === "ready" && ` On the Mumbai–Pune Expressway it is ${camera.value.mistakes.km.length} of ${whole(finds)}.`}</p>
              {camera.state === "ready" && (
                <>
                  <div className="halves" aria-hidden="true"><div style={{ flex: camera.value.vehicles.km.length }} /><div style={{ flex: camera.value.mistakes.km.length }} /></div>
                  <ul className="key" style={{ marginTop: 14 }}><li><i style={{ "--c": "var(--before)" } as CSSProperties} />{whole(camera.value.vehicles.km.length)} the right way</li><li><i style={{ "--c": "var(--after)" } as CSSProperties} />{camera.value.mistakes.km.length} the wrong way</li></ul>
                </>
              )}
              <p className="soft" style={{ marginTop: 18 }}>These few are nearly always mistakes. The same number is taken out of every average.</p></div></Rise>
            <Rise i={1}><div className="card pad" style={{ minHeight: 0 }}><h3>The satellite’s design predicts the direction</h3>
              <p className="soft" style={{ marginTop: 12 }}>Its camera is built from strips that see the colours in opposite order. So the strip number in the photo’s own data tells, before anyone looks at the road, whether traffic will seem to drive forwards or backwards. We asked this at {direction.checks} places. {direction.right} answers were right, and the last road had too few vehicles to tell.</p>
              {west && east && <p className="soft" style={{ marginTop: 12 }}>The Mumbai–Pune Expressway crosses from one strip to the next. On one side of that line {west.backwards} of {west.backwards + west.forwards} finds seem to drive backwards. On the other side {east.backwards ? `${east.forwards} of ${east.forwards + east.backwards}` : `all ${east.forwards}`} drive forwards.</p>}</div></Rise>
          </div>
        </div>
      </section>

      {night.state === "ready" && (
        <Test tag="Still in testing" title="The eye|*for the dark*" figure={<NightChart night={night.value} />}>
          <p>A radar image is built up while the satellite flies past. A vehicle that moves meanwhile lands in the wrong place, about 20 metres off for every km/h.</p>
          <p>We took {radar.finland.trucks} real trucks from a Finnish sensor and worked out where each should land, about 1.7 km beside the road. They were there, {Math.round(radar.finland.offset_m)} metres from the predicted spot on average, and {Math.round(radar.finland.strength)} times clearer than the noise.</p>
          <p>In India, {radar.photos} radar photos of {radar.roads} highways show the same crowd of trucks at 35 to 55 km/h. For one single road there are still too few photos. So this is a promise, not yet a product.</p>
        </Test>
      )}

      <section className="band">
        <div className="wrap">
          <Head tag="Honest" title="Where it *failed*"><p>Each of these cost us a claim, and made the numbers above better.</p></Head>
          <ul className="fails">
            <li><strong>Averages that were too high</strong><span className="soft">Until the last days before the deadline, our averages were 5 to 9 km/h too high, and a real slow-down of 5 km/h came out as 3.7. Faint, slow trucks were missed. The brake test above showed it. Now every vehicle has its own limit, and the test comes out right.</span></li>
            <li><strong>Cars among the trucks</strong><span className="soft">Above 100 km/h, {Math.round(who.faster.cars * 100)} in 100 finds were cars. They are left out now. Below, it is {Math.round(who.trucks.cars * 100)} in 100, next to {Math.round((who.trucks.trucks + who.trucks.vans) * 100)} trucks, buses and vans. The others could not be matched to any vehicle.</span></li>
            <li><strong>The market at Ratulia</strong><span className="soft">IIT Kharagpur found that barricades slow the trucks to 30 km/h at this market on NH-16. So we expected to see hardly any there. We found 13 where 14 would be normal. The barricades are temporary and we do not know the exact spot, so we claim nothing from it.</span></li>
            <li><strong>Town roads</strong><span className="soft">On {sensors.slow_roads.stations} slower Finnish town roads it found only {sensors.slow_roads.found} of {sensors.slow_roads.passed} trucks. It is made for open highways.</span></li>
            <li><strong>Quiet roads</strong><span className="soft">With little traffic, road averages were off by {Math.round(sensors.quiet.miss)} km/h, one even by {Math.round(sensors.all_checks.worst)}. The tool now says when there is too little traffic.</span></li>
            <li><strong>Queues at toll gates</strong><span className="soft">Waiting trucks stand somewhere else every day. Their light mixed into patterns that looked like fast vehicles. A stricter rule for restless places removed them. We saw it only because the toll-gate test above got worse.</span></li>
            <li><strong>Bhubaneswar to Cuttack</strong><span className="soft">The bright road surface hides the vehicles. We found almost none and left this stretch out.</span></li>
            <li><strong>A new barrier-free toll gate</strong><span className="soft">At Gharaunda on NH-44 the gates opened in June 2026. There are too few clear days since then to see a change.</span></li>
            <li><strong>Mixing old and new photos</strong><span className="soft">Our first version found only {old.first_version.new.right} vehicles in {old.first_version.new.photos} newer photos when they were mixed with older ones. The corrected version finds {old.corrected.new.right}. We noticed it only when we tested our own claim about 2018.</span></li>
            <li><strong>Naming single villages</strong><span className="soft">An early rule flagged one village in Bihar. A second test on fresh photos did not confirm it, so we dropped the rule. Now every kilometre gets an average, and needs at least 20 vehicles for it.</span></li>
            <li><strong>Comparing with all years at once</strong><span className="soft">A road changes: new asphalt, growing trees. At first every photo was compared with all others, and half of the trucks drowned in those changes. Now it is compared with the nine closest in time. On the Mumbai–Pune Expressway that doubled the finds.</span></li>
            <li><strong>Favourite speeds</strong><span className="soft">In our first version no truck ever drove 64 or 80 km/h. That was our arithmetic, not the traffic. A finer fit removed the gaps and cut the error of a single truck from 10 to {t.miss.toFixed(0)} km/h against the Finnish sensors.</span></li>
            <li><strong>A radar surprise that was not one</strong><span className="soft">On NH-27 the radar first showed a perfect crowd of trucks. It was something beside the road that flickers. A stricter filter removed it.</span></li>
          </ul>
        </div>
      </section>

      <section className="band">
        <div className="wrap two">
          <Head left tag="Code" title="Run it *yourself*"><p>Every number comes from small files that ship with the code. No internet and no account needed.</p></Head>
          <Rise i={1}>
            <div className="card"><pre className="code">{"pip install -r requirements.txt\n\n"}{["road mumbai-pune", "verdict mumbai-pune", "validate", "serve"].map((c) => <span key={c}>python -m flyover <b>{c}</b>{"\n"}</span>)}</pre></div>
          </Rise>
        </div>
      </section>

      <section className="band" id="credit">
        <div className="wrap">
          <Head tag="Credit" title="Who did *what*">
            <p>That moving vehicles split into colours in Sentinel-2 photos was known before us. What we added: Indian highways, putting missed slow trucks back in, averages checked against sensors, verdicts on fixes from the past, a six-way rule, the brake test, and the radar test.</p>
          </Head>
          <Rise>
            <div className="card pad">
              <table className="ways words-right">
                <thead><tr><th scope="col">Earlier work we build on</th><th scope="col">What it gave us</th></tr></thead>
                <tbody>
                  <tr><td><a href="https://www.mdpi.com/2072-4292/14/7/1595">Fisser and others, 2022</a></td><td>Finding moving trucks in Sentinel-2 photos</td></tr>
                  <tr><td><a href="https://arxiv.org/abs/2608.22116">HeiGIT and others, 2026</a></td><td>Speeds on European main roads from the three colours</td></tr>
                  <tr><td><a href="https://isprs-annals.copernicus.org/articles/V-1-2022/57/2022/">Binet and others, 2022</a></td><td>The exact time between the colours, and the sensor strips</td></tr>
                  <tr><td>Lynden-Bell, 1971</td><td>How astronomers count stars that are too faint to see. Here it puts missed slow trucks back in</td></tr>
                  <tr><td>Nilsson, 2004, and the <a href="https://www.who.int/news-room/fact-sheets/detail/road-traffic-injuries">World Health Organization</a></td><td>1% more speed means about 4% more risk of a fatal crash</td></tr>
                  <tr><td>Rosén and Sander, 2009</td><td>The chance that a person on foot dies at each speed</td></tr>
                  <tr><td>IIT Madras, <a href="https://coers.iitm.ac.in/project/madras-matrix-a-framework-for-computing-posted-speed-limits/">Madras Matrix</a></td><td>A method for speed limits that needs measured speeds</td></tr>
                </tbody>
              </table>
            </div>
          </Rise>
        </div>
      </section>

      <section className="last">
        <Glow />
        <div className="wrap"><Title text="Now try it on|*your* highway." /><div className="row mid"><Ring to="/check">Check any highway<Arrow /></Ring><Link to="/pilot" className="btn ghost" style={{ minHeight: 56, padding: "0 28px" }}>Plan a pilot</Link></div></div>
      </section>
    </>
  );
}
