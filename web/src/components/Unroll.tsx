import { useEffect, useRef, useState, type CSSProperties } from "react";
import { livedIn, type Kilometre, type Road } from "../lib/data";
import { picture } from "../lib/live";
import { settle, still, useSeen } from "../lib/motion";

const METRES_PER_PIXEL = 8;
const STRIP_ROWS = 81;
const SIZE = { tall: 260, short: 190 };
const HEAD = 92;
const FOOT = 44;
const GLIDE = 2600;

const TONES = [["#e9eef6", "vehicle under 60 km/h"], ["#ffb45c", "60 to 80"], ["#ff5a4a", "80 and faster"]] as const;
const tone = (speed: number) => (speed >= 80 ? TONES[2][0] : speed >= 60 ? TONES[1][0] : TONES[0][0]);

/** A milestone like the ones beside every National Highway, but it tells the speed instead of the distance. */
function Stone({ x, k, near }: { x: number; k: Kilometre; near: boolean }) {
  const none = k.average == null;
  return (
    <g transform={`translate(${x - 34} 12)`}>
      <path d="M0 80V31Q0 0 34 0Q68 0 68 31V80Z" fill="#f4f5f7" />
      <path d="M0 30Q1 0 34 0Q67 0 68 30Z" fill={near ? "#ff8d55" : "#9aa1ab"} />
      <text x="34" y="22" fontSize="13" fontWeight="650" textAnchor="middle" fill="#0a0c0e">km {k.km + 1}</text>
      <text x="34" y={none ? 58 : 62} fontSize={none ? 13 : 30} fontWeight={none ? 500 : 600} textAnchor="middle" fill="#0a0c0e" letterSpacing={none ? 0 : "-0.03em"}>
        {none ? "too few" : Math.round(k.average!)}
      </text>
    </g>
  );
}

const Little = ({ top }: { top: string }) => (
  <svg width="19" height="22" viewBox="0 0 68 80" aria-hidden="true"><path d="M0 80V31Q0 0 34 0Q68 0 68 31V80Z" fill="#f4f5f7" /><path d="M0 34Q1 0 34 0Q67 0 68 34Z" fill={top} /></svg>
);

/** The highway cut out of the satellite photo and laid flat, with every vehicle where it was seen. */
export function Unroll({ road, from = 0 }: { road: Road; from?: number }) {
  const scroll = useRef<HTMLDivElement>(null);
  const [tall, setTall] = useState(SIZE.tall);
  const drag = useRef<{ x: number; from: number } | null>(null);
  const glide = useRef(0);

  useEffect(() => {
    const fit = () => setTall(window.innerWidth < 720 ? SIZE.short : SIZE.tall);
    fit();
    window.addEventListener("resize", fit);
    return () => { window.removeEventListener("resize", fit); cancelAnimationFrame(glide.current); };
  }, []);

  const metre = tall / STRIP_ROWS / METRES_PER_PIXEL;
  const width = road.km[0] * 1000 * metre;
  const middle = HEAD + tall / 2;
  const v = road.vehicles;
  const far = road.km[1] ?? road.km[0];
  const stones = road.kilometres ?? [];

  // Drives along the road once, up to the place worth looking at. Any touch stops it.
  const box = useSeen<HTMLDivElement>(() => {
    const target = scroll.current;
    if (!target) return;
    const end = Math.min(from * 1000 * metre, target.scrollWidth - target.clientWidth);
    if (still()) { target.scrollLeft = end; return; }
    const begun = performance.now();
    const step = (now: number) => {
      const t = Math.min(1, (now - begun) / GLIDE);
      target.scrollLeft = end * (from ? settle(t) : 0);
      if (t < 1 && from) glide.current = requestAnimationFrame(step);
    };
    glide.current = requestAnimationFrame(step);
  });
  const hold = () => cancelAnimationFrame(glide.current);
  const judged = stones.some((k) => k.average != null);
  const houses = road.fenced ? [] : (road.houses?.[0] ?? []);

  return (
    <div className="unroll" ref={box}>
      <div
        className="unroll-scroll" ref={scroll} tabIndex={0} role="group"
        aria-label={`${road.name} from above, ${road.km[0].toFixed(1)} km long, with ${v.km.length} vehicles. Scroll sideways to follow the road.`}
        onWheel={hold} onTouchStart={hold} onKeyDown={hold}
        onPointerDown={(e) => { hold(); if (e.pointerType === "mouse" && scroll.current) drag.current = { x: e.clientX, from: scroll.current.scrollLeft }; }}
        onPointerMove={(e) => { if (drag.current && scroll.current) scroll.current.scrollLeft = drag.current.from - (e.clientX - drag.current.x); }}
        onPointerUp={() => { drag.current = null; }} onPointerLeave={() => { drag.current = null; }}
      >
        <div className="unroll-in" style={{ width, height: tall + HEAD + FOOT, minWidth: "100%" }}>
          <div style={{ position: "absolute", left: 0, top: HEAD, width, height: tall }}>
            <img src={picture("strips", road.id)} alt="" draggable={false} />
          </div>
          <svg width={width} height={tall + HEAD + FOOT} aria-hidden="true" style={{ fontFamily: "inherit" }}>
            {v.km.map((km, i) => {
              const along = v.side[i] === 0 ? km : road.km[0] * (1 - km / far);
              const y = middle + (v.side[i] === 0 ? -1 : 1) * 10;
              const half = Math.max(3, v.speed[i] * 0.085);
              return <line key={i} x1={along * 1000 * metre - half} x2={along * 1000 * metre + half} y1={y} y2={y} stroke={tone(v.speed[i])} strokeWidth="3.4" strokeLinecap="round" />;
            })}
            {houses.map((share, i) => share > 0.25 && <rect key={i} x={i * 100 * metre} y={HEAD + tall} width={100 * metre + 0.6} height="6" fill="#ff8d55" />)}
            {judged && stones.map((k) => <Stone key={k.km} k={k} near={!road.fenced && livedIn(k)} x={Math.min((k.km + 0.5) * 1000 * metre, width - 40)} />)}
            {Array.from({ length: Math.floor(road.km[0]) + 1 }, (_, km) => (
              <g key={km} transform={`translate(${km * 1000 * metre} ${HEAD + tall + 6})`}>
                <line y2="9" stroke="#6b727c" strokeWidth="1.5" />
                <text x={km === 0 ? 4 : 0} y="27" fontSize="15" fill="#abb0b9" textAnchor={km === 0 ? "start" : "middle"}>{km} km</text>
              </g>
            ))}
          </svg>
        </div>
      </div>
      <div className="wrap" style={{ paddingBlock: 16 }}>
        <ul className="key">
          {judged && houses.length > 0 && <li><Little top="#ff8d55" />average speed, houses beside the road</li>}
          {judged && <li><Little top="#9aa1ab" />average speed{houses.length > 0 ? ", open land" : ""}</li>}
          {TONES.map(([colour, text]) => <li key={text}><i className="dash" style={{ "--c": colour } as CSSProperties} />{text}</li>)}
          {houses.some((h) => h > 0.25) && <li><i className="dash" style={{ "--c": "#ff8d55", height: 6, borderRadius: 0 } as CSSProperties} />houses</li>}
        </ul>
      </div>
    </div>
  );
}
