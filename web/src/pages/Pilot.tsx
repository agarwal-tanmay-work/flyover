import type { CSSProperties } from "react";
import { Glow } from "../components/Sky";
import { Arrow, Head, Ring, Rise, Title } from "../components/Type";
import { Link, useTitle } from "../lib/route";

const PLAN = [
  ["Week 1 and 2", "List the fixes", "Pick one corridor. Write down past fixes with their dates: cameras, bar markings, humps, signs. Thirty places are enough."],
  ["Week 3", "Check on the ground", "Stand at five spots for one hour with a speed gun, between 10 and 11 am. Compare the averages with the satellite."],
  ["Week 4 to 8", "Judge the past", "The photos already exist. FLYOVER gives a verdict for three kinds of fixes, ten places each."],
  ["Week 9 to 13", "Fix the next place", "Take the fastest kilometre beside houses to the District Highway Safety Task Force. FLYOVER keeps watching after the work."],
] as const;

const WHO = [
  ["Road agency, such as NHAI or a state PWD", "Names the corridor and the past fixes", "2 days"],
  ["One student or engineer, for example at IIT Madras", "Runs FLYOVER, measures at five spots, writes the briefs", "3 months"],
  ["Traffic police", "Lends the speed gun and stands along", "5 mornings"],
  ["District Highway Safety Task Force", "Decides on the next fix with the brief in hand", "1 meeting"],
] as const;

const COST = [
  ["Satellite photos", "₹0"], ["Anything on the road", "₹0"], ["Software, on a laptop that is already there", "₹0"],
  ["One student for three months", "₹60,000"], ["Travel to five spots", "₹25,000"], ["Internet, printing and reserve", "₹15,000"],
] as const;

const RISKS = [
  ["Clouds", "Most clear photos come between November and May. A pilot that starts in January has the best months ahead."],
  ["Something else changed too", "A new toll or roadworks can also change the speed. So in the pilot each verdict is checked against a stretch nearby that got no fix."],
  ["A quiet road", "Few trucks give no average. Places with the same fix are put together, and FLYOVER says “cannot tell yet” when it is still not enough."],
  ["Nobody believes it", "Every single vehicle can be opened in the European Space Agency’s own viewer. And week 3 comes before any verdict."],
] as const;

/** An empty list of fixes, in the form that the website and `python -m flyover pool` read. */
function saveList() {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob(["name,lat,lon,date,kind\nExample village,21.7560,75.1570,2024-07-19,bar markings\n"], { type: "text/csv" }));
  link.download = "flyover-list-of-fixes.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
}

export function Pilot() {
  useTitle("Pilot");
  return (
    <>
      <section className="band" style={{ overflow: "clip", paddingBottom: "clamp(36px, 5vw, 64px)" }}>
        <div style={{ position: "absolute", inset: "-260px 0 auto", height: 460, opacity: 0.62 }}><Glow /></div>
        <div className="wrap" style={{ position: "relative" }}>
          <Head as="h1" tag="Pilot" title="Ninety days to a|*first answer*">
            <p>How a road agency can try FLYOVER on one corridor: what happens, who does it, what it costs, and when to stop.</p>
          </Head>
          <div className="plan">
            {PLAN.map(([when, title, text], i) => (
              <Rise key={when} i={i + 2}><div className="card"><i style={{ "--i": i } as CSSProperties} /><span className="when">{when}</span><h3>{title}</h3><p>{text}</p></div></Rise>
            ))}
          </div>
          <div className="row mid gap-l"><Link to="/pilot/sheet" className="btn">Print the speed gun sheet<Arrow /></Link><Link to="/pilot/phone" className="btn ghost">No speed gun? Use your phone</Link><button className="btn ghost" onClick={saveList}>Download an empty list of fixes</button></div>
        </div>
      </section>

      <section className="band">
        <div className="wrap two top">
          <div>
            <Head left tag="People" title="Who *does what*" />
            <Rise className="gap"><div className="card pad wide"><table className="ways">
              <thead><tr><th scope="col">Who and what</th><th scope="col">Time</th></tr></thead>
              <tbody>{WHO.map(([who, what, time]) => <tr key={who}><td><strong>{who}</strong><br /><span className="soft">{what}</span></td><td>{time}</td></tr>)}</tbody>
            </table></div></Rise>
          </div>
          <div>
            <Head left tag="Cost" title="About *one lakh*" />
            <Rise className="gap" i={1}><div className="card pad"><table className="ways">
              <thead><tr><th scope="col">For three months, our estimate</th><th scope="col">Rupees</th></tr></thead>
              <tbody>{COST.map(([what, cost]) => <tr key={what}><td>{what}</td><td>{cost}</td></tr>)}<tr className="marked"><td>Together</td><td><strong>₹1,00,000</strong></td></tr></tbody>
            </table></div></Rise>
          </div>
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="Targets" title="What has to|*come out*"><p>Three numbers decide whether to go on. The first one can end the pilot after three weeks.</p></Head>
          <div className="three">
            <Rise><div className="card point"><p className="big" style={{ margin: 0, color: "var(--ink)" }}>4 of 5</p><p>spots where satellite and speed gun differ by less than 5 km/h. If fewer agree, stop and find out why.</p></div></Rise>
            <Rise i={1}><div className="card point"><p className="big" style={{ margin: 0, color: "var(--ink)" }}>3 verdicts</p><p>on kinds of fixes that India already pays for. Weak ones are named, good ones are copied.</p></div></Rise>
            <Rise i={2}><div className="card point"><p className="big" style={{ margin: 0, color: "var(--ink)" }}>−5 km/h</p><p>for trucks and buses where a weak fix is replaced by one that works. From 58 km/h, that is about 30% less risk of a fatal crash.</p></div></Rise>
          </div>
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <Head tag="Risks" title="What could|*go wrong*" />
          <ul className="fails">{RISKS.map(([name, text]) => <li key={name}><strong>{name}</strong><span className="soft">{text}</span></li>)}</ul>
        </div>
      </section>

      <section className="band">
        <div className="wrap two">
          <Head left tag="After that" title="From one corridor|to *all of India*">
            <p>Another road needs no new equipment, only another line on the map. The satellite already photographs all of them.</p>
            <p>A road agency gets one list for all its fixes, every season: this worked, this did not, look here next.</p>
          </Head>
          <Rise i={1}><dl className="facts" style={{ gridTemplateColumns: "repeat(2, minmax(0, 1fr))" }}>
            <div><dt>One check of 9 km</dt><dd>about 15 seconds online</dd></div><div><dt>1,000 km of highway</dt><dd>3 hours</dd></div>
            <div><dt>Internet for 1,000 km</dt><dd>27 GB</dd></div><div><dt>Equipment per road</dt><dd>none</dd></div>
          </dl></Rise>
        </div>
      </section>

      <section className="last">
        <Glow />
        <div className="wrap"><Title text="One corridor, one list,|*one hour* with a speed gun." /><Ring to="/check">Check a highway now<Arrow /></Ring></div>
      </section>
    </>
  );
}

/** The page for the hour on the ground. */
export function Sheet() {
  useTitle("Speed gun sheet");
  return (
    <div className="desk wrap">
      <div className="row mid no-print"><button className="btn" onClick={() => window.print()}>Print or save as PDF</button><Link to="/pilot" className="btn ghost">Back to the pilot</Link></div>
      <article className="paper">
        <h1>Speed gun sheet</h1>
        <p className="soft" style={{ marginTop: 10 }}>One sheet for one direction. It tells whether the satellite reads this road correctly.</p>
        <table className="grid60" style={{ marginTop: 22 }}>
          <tbody>
            <tr><td style={{ width: "50%" }}>Highway and direction:</td><td>Point (from the phone map):</td></tr>
            <tr><td>Date:</td><td>From ______ to ______ o’clock</td></tr>
            <tr><td>Name:</td><td>Speed gun, model and last test:</td></tr>
          </tbody>
        </table>
        <ol className="steps" style={{ marginTop: 24 }}>
          <li>Go on a clear day, between 10 and 11 am, together with the traffic police. Stand safely behind the barrier.</li>
          <li>Measure only trucks and buses that drive freely. No cars, no tractors, no queues.</li>
          <li>Write down the first 60, one after the other. Do not leave out slow or fast ones.</li>
          <li>Add them up and divide by 60. With 60 vehicles the average is good to about 3 km/h.</li>
        </ol>
        <table className="grid60" aria-label="Sixty fields for speeds in km/h">
          <tbody>{Array.from({ length: 10 }, (_, r) => <tr key={r}>{Array.from({ length: 6 }, (_, c) => <td key={c} style={{ width: "16.66%" }}>{c * 10 + r + 1}</td>)}</tr>)}</tbody>
        </table>
        <table className="grid60"><tbody><tr><td style={{ width: "33%" }}>Sum:</td><td style={{ width: "33%" }}>Average:</td><td>Satellite says:</td></tr></tbody></table>
      </article>
    </div>
  );
}
