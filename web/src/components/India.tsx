import { useState, type CSSProperties } from "react";
import type { India as Shape, RoadRow } from "../lib/data";
import { whole } from "../lib/format";
import { useSeen } from "../lib/motion";
import { go, Link } from "../lib/route";
import { Arrow } from "./Type";

// The satellite sees a strip 290 km wide. On this map that is 90 units. It flies from north-north-east
// to south-south-west, so each strip leans: 194 units to the left over the height of the map.
const STRIP = 90;
const LEAN = 194;
const EACH = 170; // milliseconds between two strips

const heat = (speed: number | null) => ((speed ?? 0) >= 70 ? "#ff8d55" : "#6eaaff");

export function Map({ shape, roads, on, hover }: { shape: Shape; roads: RoadRow[]; on: string | null; hover: (id: string | null) => void }) {
  const ref = useSeen<SVGSVGElement>();
  const shown = roads.find((r) => r.id === on);
  const strips = Math.ceil((shape.width + LEAN) / STRIP);
  /** The moment the light of the passing satellite reaches this place. */
  const when = (r: RoadRow) => {
    const strip = Math.floor((shape.width + LEAN - (r.x + (LEAN * r.y) / shape.height)) / STRIP);
    return strip * EACH + (r.y / shape.height) * 620 + 120;
  };
  return (
    <svg ref={ref} className="map" viewBox={`0 0 ${shape.width} ${shape.height}`} role="group" aria-label="Map of India with the measured highway stretches">
      <defs>
        {/* One path, not many: browsers would first merge them, and that blocks the page for most of a second. */}
        <clipPath id="land"><path d={shape.land.join(" ")} /></clipPath>
        <linearGradient id="swath" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#ff8147" stopOpacity="0" /><stop offset="0.6" stopColor="#ff8147" stopOpacity="0.32" />
          <stop offset="0.86" stopColor="#4c93ff" stopOpacity="0.62" /><stop offset="1" stopColor="#cfe3ff" stopOpacity="0.95" />
        </linearGradient>
      </defs>
      {shape.land.map((d, i) => <path key={i} className="land" d={d} />)}
      <g clipPath="url(#land)" aria-hidden="true">
        <g transform={`matrix(1 0 ${-LEAN / shape.height} 1 0 0)`}>
          {Array.from({ length: strips }, (_, i) => (
            <rect key={i} className="swath" style={{ "--i": i } as CSSProperties} x={shape.width + LEAN - (i + 1) * STRIP} y="0" width={STRIP - 1.5} height={shape.height} fill="url(#swath)" />
          ))}
        </g>
      </g>
      {Object.entries(shape.roads).map(([name, d]) => <path key={name} className="way" d={d} />)}
      {roads.map((road) => (
        <g
          key={road.id} className={`pin${road.id === on ? " on" : ""}`} role="link" tabIndex={0} aria-label={`${road.name}, ${road.ref}: ${whole(road.average)} km/h`}
          style={{ "--c": heat(road.average), "--when": `${when(road)}ms` } as CSSProperties}
          onPointerEnter={() => hover(road.id)} onPointerLeave={() => hover(null)} onFocus={() => hover(road.id)} onBlur={() => hover(null)}
          onClick={() => go(`/roads/${road.id}`)} onKeyDown={(e) => { if (e.key === "Enter") go(`/roads/${road.id}`); }}
        >
          <circle className="hit" cx={road.x} cy={road.y} r="26" />
          <g className="in"><circle className="halo" cx={road.x} cy={road.y} r="20" /><circle className="core" cx={road.x} cy={road.y} r="8" /></g>
        </g>
      ))}
      {shown && (
        <text pointerEvents="none" x={shown.x > shape.width * 0.6 ? shown.x - 26 : shown.x + 26} y={shown.y + 8} textAnchor={shown.x > shape.width * 0.6 ? "end" : "start"}>
          {shown.name.split(",")[0]} {whole(shown.average)} km/h
        </text>
      )}
    </svg>
  );
}

export function List({ roads, on, hover }: { roads: RoadRow[]; on: string | null; hover: (id: string | null) => void }) {
  return (
    <table className="list">
      <thead><tr><th scope="col">Highway stretch</th><th scope="col">Vehicles</th><th scope="col">Average</th></tr></thead>
      <tbody>
        {roads.map((road) => (
          <tr key={road.id} className={road.id === on ? "on" : ""} onPointerEnter={() => hover(road.id)} onPointerLeave={() => hover(null)}>
            <td>
              <Link to={`/roads/${road.id}`} onFocus={() => hover(road.id)} onBlur={() => hover(null)}>
                <span className="place">{road.name}</span>
                <span className="soft">{road.ref === "MPE" || road.ref === "Yamuna Expressway" ? "Expressway" : road.ref}, {road.state}</span>
              </Link>
            </td>
            <td><span className="num soft">{whole(road.count)}</span></td>
            <td><span className="num"><b>{whole(road.average)}</b> km/h</span></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Every road is on the map. With `few`, the list shows one road for each of the busiest states. */
export function MapAndList({ shape, roads, few }: { shape: Shape; roads: RoadRow[]; few?: number }) {
  const [on, hover] = useState<string | null>(null);
  const seen = new Set<string>();
  const short = [...roads].sort((a, b) => b.count - a.count).filter((r) => !seen.has(r.state) && seen.add(r.state)).slice(0, few);
  return (
    <div className="india">
      <div className="stay">
        <Map shape={shape} roads={roads} on={on} hover={hover} />
        <ul className="key" style={{ marginTop: 18 }}><li><i style={{ "--c": "#ff8d55" } as CSSProperties} />70 km/h and faster</li><li><i style={{ "--c": "#6eaaff" } as CSSProperties} />slower</li></ul>
      </div>
      <div>
        <List roads={few ? short : roads} on={on} hover={hover} />
        {few && <div className="row gap"><Link to="/roads" className="btn">See all {roads.length} roads<Arrow /></Link></div>}
      </div>
    </div>
  );
}
