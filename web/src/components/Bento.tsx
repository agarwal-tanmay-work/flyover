import { useMemo, type CSSProperties, type ReactNode } from "react";
import { bySpeed, livedIn, type Road } from "../lib/data";
import { whole } from "../lib/format";
import { useSeen } from "../lib/motion";
import { Link } from "../lib/route";
import { Swarm, type Group } from "./Swarm";
import { Arrow } from "./Type";

function Card({ to, title, text, more, view, flip = false, lamp, i }: { to: string; title: string; text: string; more: string; view: ReactNode; flip?: boolean; lamp?: string; i: number }) {
  const ref = useSeen<HTMLDivElement>();
  return (
    <div ref={ref} className="rise" style={{ "--i": i } as CSSProperties}>
      <Link to={to} className={flip ? "card flip" : "card"}>
        <div className="txt"><h3>{title}</h3><p>{text}</p><span className="more">{more}<Arrow /></span></div>
        <div className="view" style={lamp ? ({ "--lamp": lamp } as CSSProperties) : undefined}>{view}</div>
      </Link>
    </div>
  );
}

const WARM = "rgb(255 116 54 / 0.26)";

/** Ten places with the same fix run together into one answer. A drawing, not a measurement. */
function Hub() {
  const rows = Array.from({ length: 10 }, (_, i) => 22 + i * 23);
  const wire = (y: number) => `M74 ${y}C220 ${y} 236 126 352 126`;
  return (
    <svg className="hub" viewBox="0 0 520 252" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
      <defs><linearGradient id="wire" gradientUnits="userSpaceOnUse" x1="74" x2="352" y1="0" y2="0"><stop offset="0" stopColor="#4c93ff" /><stop offset="1" stopColor="#ff8147" /></linearGradient></defs>
      {rows.map((y, i) => (
        <g key={y}>
          <path className="wire" d={wire(y)} />
          <path className="pulse" d={wire(y)} style={{ "--i": i } as CSSProperties} />
          <rect x="46" y={y - 6} width="22" height="12" rx="4" fill="#1d2127" stroke="rgb(255 255 255 / 0.3)" />
        </g>
      ))}
      <circle cx="386" cy="126" r="34" fill="#12161b" stroke="#ff8d55" strokeWidth="1.6" />
      <path d="M373 127l9 9 18-20" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** What FLYOVER answers, on four cards. The numbers on them are real. */
export function Bento({ camera, groups, long }: { camera: Road; groups: Group[]; long: Road }) {
  const both = useMemo<Group[]>(() => {
    const half = Math.ceil(groups.length / 2);
    return [groups.slice(0, half), groups.slice(half)].map((part, i) => {
      const items = part.flatMap((g) => g.items);
      const all = part.reduce((n, g) => n + g.items.length, 0);
      return { label: "", note: "", items: items.filter((_, n) => n % 5 === 0), average: part.reduce((sum, g) => sum + (g.average ?? 0) * g.items.length, 0) / all, low: null, high: null, after: i === 1 };
    });
  }, [groups]);
  const stones = (long.kilometres ?? []).filter((k) => k.average != null);
  const low = Math.min(...stones.map((k) => k.average!)) - 9;
  const high = Math.max(...stones.map((k) => k.average!)) + 1;
  const spot = stones.filter(livedIn).sort(bySpeed)[0];
  return (
    <div className="bento">
      <Card i={0} to={`/roads/${camera.id}`} title="Did the fix work?" text="Speeds before and after any fix since 2019, measured six ways. Blue is before, orange is after." more="See a real verdict"
        view={<Swarm road={camera} groups={both} mini />} />
      <Card i={1} flip lamp={WARM} to={`/roads/${long.id}`} title="Where is the next one needed?" text="Every kilometre gets its own speed. The fastest ones beside houses come first." more="Open this road"
        view={<div className="bars" aria-hidden="true">{stones.map((k, i) => <div key={k.km} className={livedIn(k) ? "hot" : ""} style={{ "--i": i, "--h": `${((k.average! - low) / (high - low)) * 100}%` } as CSSProperties}><span>{whole(k.average)}</span></div>)}</div>} />
      <Card i={0} flip lamp={WARM} to="/check" title="Which kind of fix works?" text="Did ten villages get the same bar markings? Judge them together. One village alone would need about ten times as long." more="Check a fix"
        view={<Hub />} />
      <Card i={1} to={`/roads/${long.id}/brief`} title="What do I take to the meeting?" text="One click turns a road into a page for the District Highway Safety Task Force: the place, the evidence and the next steps." more="See the page"
        view={
          <div className="sheet" aria-hidden="true">
            <small>For the District Highway Safety Task Force</small>
            <strong>Trucks average {whole(spot?.average)} km/h beside the houses at {spot?.place || long.name.split(",")[0]}</strong>
            {[96, 88, 93, 62, 90, 84, 95].map((w, i) => <i key={i} style={{ width: `${w}%`, marginTop: i === 4 ? 20 : undefined }} />)}
          </div>
        } />
    </div>
  );
}
