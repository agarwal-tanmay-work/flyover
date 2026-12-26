import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { Problem } from "../components/Frame";
import { Glow } from "../components/Sky";
import { Arrow, Head, Rise, Ring, Title } from "../components/Type";
import { Call, Six, type Part, type Settled } from "../components/Verdict";
import { useData } from "../lib/data";
import { begin, server as askServer, stop, watch, type Job, type Question, type Server } from "../lib/live";
import { whole } from "../lib/format";
import { go, Link, useQuery, useTitle } from "../lib/route";
import { RoadView, type FullRoad } from "./RoadPage";

interface Highway { name: string; ref: string; lat: number; lon: number; state?: string; id?: string }

const STEPS = ["Following the road on the map", "Finding satellite passes", "Reading photos", "Finding vehicles", "Cutting out the vehicles", "Looking for houses beside the road", "Answering six ways"];

/** Accepts "21.75, 75.15" and links copied from Google Maps. */
export function readPoint(text: string): { lat: number; lon: number } | null {
  const pin = text.match(/!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)/) ?? text.match(/@(-?\d+\.\d+),(-?\d+\.\d+)/) ?? text.match(/^\s*(-?\d{1,2}(?:\.\d+)?)\s*[, ]\s*(-?\d{1,3}(?:\.\d+)?)\s*$/);
  if (!pin) return null;
  const lat = Number(pin[1]);
  const lon = Number(pin[2]);
  return lat > 6 && lat < 37.5 && lon > 68 && lon < 97.6 ? { lat, lon } : null;
}

function search(all: Highway[], text: string): Highway[] {
  const words = text.toLowerCase().replace(/\bnh[\s-]*(\d+)/g, "nh-$1").split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return all.filter((h) => { const t = `${h.name} ${h.ref} ${h.state ?? ""}`.toLowerCase(); return words.every((w) => t.includes(w)); }).slice(0, 7);
}

export function Check() {
  useTitle("Check a road");
  const query = useQuery();
  const asked = new URLSearchParams(query);
  const id = asked.get("id");
  return id ? <Running id={id} dated={asked.has("fix")} /> : <Ask />;
}

/** Reads a table with the columns name, lat, lon and date. The same file works with `python -m flyover pool`. */
export function readList(text: string): { name: string; lat: number; lon: number; date: string }[] {
  const [head = "", ...lines] = text.replace(/^\uFEFF/, "").split(/\r?\n/).filter((l) => l.trim());
  const cells = (line: string) => line.split(/[,;\t]/).map((c) => c.trim().replace(/^"|"$/g, ""));
  const names = cells(head).map((n) => n.toLowerCase());
  const at = (n: string) => names.indexOf(n);
  if (at("lat") < 0 || at("lon") < 0 || at("date") < 0) return [];
  return lines.map(cells).map((c, i) => ({ name: c[at("name")] || `Place ${i + 1}`, lat: Number(c[at("lat")]), lon: Number(c[at("lon")]), date: c[at("date")] ?? "" }))
    .filter((r) => r.lat > 6 && r.lat < 37.5 && r.lon > 68 && r.lon < 97.6 && /^\d{4}-\d{2}-\d{2}$/.test(r.date));
}

interface Spot { key: number; text: string; picked: Highway | null; date: string }
const MOST = 10;

/** One place: which highway, and the day its fix was finished. */
function Place({ spot, set, remove, number, many, highways, today }: {
  spot: Spot; set: (change: Partial<Spot>) => void; remove?: () => void; number: number; many: boolean; highways: Highway[]; today: string;
}) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const hits = useMemo(() => (spot.picked ? [] : search(highways, spot.text)), [highways, spot.text, spot.picked]);
  const choose = (h: Highway) => { set({ picked: h, text: `${h.name}, ${h.ref}` }); setOpen(false); };
  const id = `place-${spot.key}`;
  return (
    <fieldset className={many ? "spot many" : "spot"}>
      {many && (
        <legend><span>Place {number}</span>{remove && <button type="button" className="plain" onClick={remove}>Remove<span className="hide"> place {number}</span></button>}</legend>
      )}
      <div className="field">
        <label htmlFor={id}>Highway</label>
        <input
          id={id} value={spot.text} autoComplete="off" placeholder="Toll plaza, NH number or 21.756, 75.157" role="combobox" aria-expanded={open && hits.length > 0} aria-controls={`${id}-hits`} aria-autocomplete="list"
          aria-activedescendant={open && hits[active] ? `${id}-hit-${active}` : undefined}
          onChange={(e) => { set({ text: e.target.value, picked: null }); setOpen(true); setActive(0); }} onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 160)}
          onKeyDown={(e) => {
            if (!hits.length) return;
            if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setActive((n) => (n + 1) % hits.length); }
            if (e.key === "ArrowUp") { e.preventDefault(); setActive((n) => (n - 1 + hits.length) % hits.length); }
            if (e.key === "Enter" && open) { e.preventDefault(); choose(hits[active]); }
            if (e.key === "Escape") setOpen(false);
          }}
        />
        {open && hits.length > 0 && (
          <div className="options" id={`${id}-hits`} role="listbox">
            {hits.map((h, i) => (
              <button key={`${h.lat}${h.lon}`} id={`${id}-hit-${i}`} type="button" role="option" aria-selected={i === active} tabIndex={-1} onPointerDown={(e) => { e.preventDefault(); choose(h); }} onPointerEnter={() => setActive(i)}>
                <span><strong>{h.name}</strong></span><span className="soft">{h.ref}</span>
              </button>
            ))}
          </div>
        )}
        {number === 1 && <small>You can also paste a point or a link from Google Maps.</small>}
      </div>
      <div className="field">
        <label htmlFor={`${id}-date`}>Day the fix was finished {!many && <span className="soft" style={{ fontWeight: 450 }}>(optional)</span>}</label>
        <input id={`${id}-date`} type="date" value={spot.date} min="2019-01-01" max={today} onChange={(e) => set({ date: e.target.value })} />
        {number === 1 && <small>Speed cameras, rumble strips, a new toll gate: anything that should change the speed. Photos go back to 2018.</small>}
      </div>
    </fieldset>
  );
}

function Ask() {
  const highways = useData<Highway[]>("/data/highways.json");
  const [spots, setSpots] = useState<Spot[]>([{ key: 0, text: "", picked: null, date: "" }]);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const [server, setServer] = useState<Server | null>(null);
  const today = new Date().toISOString().slice(0, 10);
  const all = highways.state === "ready" ? highways.value : [];
  const many = spots.length > 1;

  useEffect(() => { askServer().then(setServer); }, []);

  const change = (key: number, part: Partial<Spot>) => { setSpots((old) => old.map((s) => (s.key === key ? { ...s, ...part } : s))); setProblem(""); };
  const add = () => setSpots((old) => [...old, { key: old.at(-1)!.key + 1, text: "", picked: null, date: old.at(-1)!.date }]);

  const load = async (file: File | undefined) => {
    if (!file) return;
    const rows = readList(await file.text());
    if (!rows.length) { setProblem("This list has no usable line. It needs the columns name, lat, lon and date, with dates like 2024-07-19."); return; }
    setSpots(rows.slice(0, MOST).map((r, i) => ({ key: Date.now() + i, text: r.name, picked: { name: r.name, ref: "", lat: r.lat, lon: r.lon }, date: r.date })));
    setProblem(rows.length > MOST ? `The website judges up to ${MOST} places at once, so the first ${MOST} are filled in. For longer lists use python -m flyover pool.` : "");
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const places: Question[] = [];
    for (const [i, s] of spots.entries()) {
      const point = s.picked ?? readPoint(s.text) ?? search(all, s.text)[0];
      const where = many ? `Place ${i + 1}: ` : "";
      if (!point) { setProblem(`${where}Pick a highway from the list, or paste a point such as 21.756, 75.157.`); return; }
      if (many && !s.date) { setProblem(`${where}Enter the day the fix was finished.`); return; }
      places.push({ lat: point.lat, lon: point.lon, date: s.date || null, name: "name" in point ? String(point.name) : "" });
    }
    if (!many && spots[0].picked?.id && !spots[0].date) { go(`/roads/${spots[0].picked.id}`); return; }
    setBusy(true);
    setProblem("");
    try {
      const id = await begin(places, server?.stream ?? false);
      go(`/check?id=${id}${places[0].date ? "&fix=1" : ""}`);
    } catch (error) {
      setProblem(error instanceof TypeError ? "The FLYOVER server is not running, so live checks are off." : (error as Error).message);
      setBusy(false);
    }
  };

  return (
    <section className="band" style={{ overflow: "clip" }}>
      <div style={{ position: "absolute", inset: "auto 0 -300px", height: 520, opacity: 0.6 }}><Glow /></div>
      <div className="wrap two top" style={{ position: "relative" }}>
        <Head as="h1" left tag="Live check" title="Check *any* highway">
          <p>Choose a divided highway in India. FLYOVER follows it on the map for about 9 km, fetches the photos and measures every truck and bus it can find. That takes between 15 seconds and 3 minutes.</p>
          <p>Add the day a fix was finished, and it compares the traffic before and after.</p>
          <p>Did ten villages get the same bar markings? Add them all. A single village sees few trucks, but together they show sooner whether that kind of fix works.</p>
        </Head>
        <Rise i={2}>
          <form className="card pad form" onSubmit={submit} noValidate>
            {spots.map((s, i) => (
              <Place key={s.key} spot={s} set={(part) => change(s.key, part)} number={i + 1} many={many} highways={all} today={today}
                remove={many ? () => setSpots((old) => old.filter((o) => o.key !== s.key)) : undefined} />
            ))}
            <div className="row" style={{ gap: "0 28px" }}>
              {spots.length < MOST && <button type="button" className="plain" onClick={add}>Add another place with the same fix</button>}
              <label className="load"><span className="plain">Load a list</span><input type="file" accept=".csv,text/csv" aria-label="Load a list of fixes from a CSV file" onChange={(e) => { load(e.target.files?.[0]); e.target.value = ""; }} /></label>
            </div>
            {problem && <Problem message={problem} />}
            {server && !server.ok && (
              <div className="note stack">
                <p><strong>Live checks run on your own computer.</strong> This copy of the site has no server behind it. Start one with <span className="mono">python -m flyover serve</span>, or look at the roads we already measured.</p>
                <Link to="/roads">See the measured roads</Link>
              </div>
            )}
            <button className="btn" disabled={busy || server?.ok === false}>
              {busy ? "Starting" : many ? `Judge this fix at ${spots.length} places` : spots[0].date ? "Compare before and after" : "Measure the speeds"}<Arrow />
            </button>
          </form>
        </Rise>
      </div>
    </section>
  );
}

interface Pooled {
  pooled: Settled & { places: Part[] };
  skipped: { name: string; why: string }[];
}

/** One verdict for one kind of fix, from all the places that got it. */
function Together({ result }: { result: Pooled }) {
  const { pooled, skipped } = result;
  return (
    <>
      <section className="band">
        <div className="wrap">
          <Head as="h1" tag="Verdict" title="Does this *kind of fix* work?">
            <p>{pooled.places.length} places got it. Each one is compared with itself, before and after, and then all of them are put together.</p>
          </Head>
          <Call settled={pooled} />
        </div>
      </section>
      <section className="band">
        <div className="wrap two wide-right top">
          <Head left tag="How sure" title="Place *by place*">
            <p>One place alone often has too few vehicles for an average. That is why they are judged together.</p>
            {skipped.map((s) => <p key={s.name} className="small"><strong>{s.name}</strong> was left out. {s.why}</p>)}
          </Head>
          <div style={{ display: "grid", gap: 16 }}>
            <Rise><div className="card pad"><Six settled={pooled} /></div></Rise>
            <Rise i={1}>
              <div className="card pad wide">
                <table className="ways">
                  <thead><tr><th scope="col">Place</th><th scope="col">Before</th><th scope="col">After</th><th scope="col">Vehicles</th><th scope="col">Clear days</th></tr></thead>
                  <tbody>{pooled.places.map((p, i) => (
                    <tr key={i}><td>{p.name}</td><td>{p.before == null ? "too few" : whole(p.before)}</td><td>{p.after == null ? "too few" : whole(p.after)}</td><td>{p.vehicles_before} + {p.vehicles_after}</td><td>{p.days_before} + {p.days_after}</td></tr>
                  ))}</tbody>
                </table>
              </div>
            </Rise>
          </div>
        </div>
      </section>
    </>
  );
}

function Running({ id, dated }: { id: string; dated: boolean }) {
  const steps = dated ? STEPS : STEPS.slice(0, -1); // the six ways only matter for a before and an after
  const [job, setJob] = useState<Job | null>(null);
  const [road, setRoad] = useState<FullRoad | Pooled | null>(null);
  const [problem, setProblem] = useState("");
  const begun = useRef(Date.now());
  const [seconds, setSeconds] = useState(0);

  useEffect(() => watch<FullRoad | Pooled>(id, (news) => { setJob(news); setSeconds(Math.round((Date.now() - begun.current) / 1000)); }, setRoad, setProblem), [id]);

  // The server may be quiet for a while. The clock goes on, so that nobody thinks it has stopped.
  useEffect(() => {
    if (road || problem) return;
    const timer = setInterval(() => setSeconds(Math.round((Date.now() - begun.current) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [road, problem]);

  if (road) {
    return (
      <>
        {"pooled" in road ? <Together result={road} /> : <RoadView road={road} />}
        <section className="last"><Glow /><div className="wrap"><Title text="Which road is *next?*" /><Ring to="/check">Check another highway<Arrow /></Ring></div></section>
      </>
    );
  }
  const now = job ? steps.indexOf(job.step) : -1;
  const part = job && now >= 0 ? (now + job.done / job.of) / steps.length : 0.02;
  return (
    <section className="work" style={{ position: "relative" }}>
      <Glow />
      <div className="wrap band" style={{ position: "relative" }}>
        {problem ? (
          <div className="stack">
            <Head as="h1" left tag="Live check" title="That did *not work*" />
            <Problem message={problem} />
            <div className="row gap"><Link to="/check" className="btn">Try another place<Arrow /></Link></div>
          </div>
        ) : (
          <div className="two" style={{ alignItems: "center" }}>
            <div>
              <p className="tag">Live check</p>
              <h1 className="page" style={{ marginTop: 22 }} aria-live="polite">{job?.state === "waiting" ? "Waiting for its turn" : job?.step || "Starting"}</h1>
              {job?.message && <p className="lead" style={{ marginTop: 16, color: "var(--ink)" }}>{job.message}</p>}
              <p className="lead num" style={{ marginTop: 14 }}>{job && job.of > 1 ? `${job.done} of ${job.of}. ` : ""}{seconds} seconds so far.</p>
              <button className="btn ghost gap" onClick={() => { stop(id).finally(() => go("/check")); }}>Stop</button>
            </div>
            <div className="card pad" style={{ display: "grid", gap: 24 }}>
              <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(part * 100)} aria-label="Progress of the check"><div style={{ transform: `scaleX(${Math.max(0.02, part)})` }} /></div>
              <ol className="jobs">
                {steps.map((s, i) => (
                  <li key={s} className={i < now ? "done" : i === now ? "now" : ""}>
                    <svg width="18" height="18" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.4" fill={i < now ? "#46d991" : i === now ? "#ff8d55" : "none"} stroke={i < now ? "#46d991" : i === now ? "#ff8d55" : "currentColor"} strokeWidth="1.4" />{i < now && <path d="M4.8 8.2l2.2 2.2 4.2-4.6" fill="none" stroke="#06120c" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />}</svg>{s}
                  </li>
                ))}
              </ol>
              <div className="ticks" aria-hidden="true">{Array.from({ length: Math.min(job && job.of > 1 ? job.of : 0, 80) }, (_, i) => <i key={i} className={i < job!.done ? "on" : ""} />)}</div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
