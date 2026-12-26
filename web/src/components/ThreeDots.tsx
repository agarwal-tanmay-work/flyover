import { useCallback, useEffect, useId, useMemo, useRef, useState, type CSSProperties } from "react";
import { still, useSeen } from "../lib/motion";

const COLUMNS = 14;
const ROWS = 5;
const PIXEL = 10; // metres
const LENGTH = 12; // a truck, metres
const WIDTH = 2.6;
const ROAD_Y = 25; // metres from the top edge
const TIMES = [0, 0.527, 1.005]; // blue, green, red
const COLOUR = ["#5a9bff", "#35d07f", "#ff5a4a"];
const START = 38;
const SLOW = 2600; // one second of satellite time, shown this many milliseconds long

const overlap = (a: number, b: number, c: number, d: number) => Math.max(0, Math.min(b, d) - Math.max(a, c));

/** What a 10 m camera records when a truck keeps moving between its three colours. */
export function ThreeDots() {
  const [speed, setSpeed] = useState(72);
  const [step, setStep] = useState(3); // how many colours have been taken
  const [moved, setMoved] = useState(true);
  const [time, setTime] = useState(0);
  const timers = useRef<number[]>([]);
  const id = useId();
  const v = speed / 3.6;
  const gap = v * TIMES[2];

  const clear = () => { timers.current.forEach(clearTimeout); timers.current = []; };
  const play = useCallback(() => {
    clear();
    if (still()) { setStep(3); setMoved(true); return; }
    setTime(0); setMoved(false); setStep(0);
    const later = (wait: number, what: () => void) => timers.current.push(window.setTimeout(what, wait));
    later(420, () => { setStep(1); setTime(SLOW); setMoved(true); });
    later(420 + (SLOW * TIMES[1]) / TIMES[2], () => setStep(2));
    later(420 + SLOW, () => setStep(3));
  }, []);
  const card = useSeen<HTMLDivElement>(play);
  useEffect(() => clear, []);

  const cells = useMemo(() => {
    const out: { x: number; y: number; fill: string }[] = [];
    for (let row = 0; row < ROWS; row++) {
      for (let column = 0; column < COLUMNS; column++) {
        const grain = ((column * 7 + row * 13) % 5) * 2;
        const base = row === 2 ? [56, 58, 63] : [25 + grain, 31 + grain, 30 + grain];
        const light = TIMES.map((t, i) => {
          if (i >= step) return 0;
          const front = START + v * t;
          const across = overlap(row * PIXEL, (row + 1) * PIXEL, ROAD_Y - WIDTH / 2, ROAD_Y + WIDTH / 2) / WIDTH;
          let share = 0;
          for (const [shift, weight] of [[-4, 0.25], [0, 0.5], [4, 0.25]]) {
            share += weight * overlap(column * PIXEL, (column + 1) * PIXEL, front - LENGTH / 2 + shift, front + LENGTH / 2 + shift) / PIXEL;
          }
          return share * across;
        });
        const [blue, green, red] = light;
        const rgb = [base[0] + red * 212, base[1] + green * 196, base[2] + blue * 216].map((c) => Math.min(255, Math.round(c)));
        out.push({ x: column * PIXEL, y: row * PIXEL, fill: `rgb(${rgb.join(" ")})` });
      }
    }
    return out;
  }, [v, step]);

  return (
    <div className="card dots" ref={card}>
      <svg viewBox={`0 0 ${COLUMNS * PIXEL} ${ROWS * PIXEL + 23}`} role="img" aria-label={`At ${speed} km/h the truck is ${Math.round(gap)} metres further on when the red photo is taken than when the blue one was.`}>
        {cells.map((c) => <rect key={`${c.x}-${c.y}`} x={c.x} y={c.y} width={PIXEL + 0.06} height={PIXEL + 0.06} fill={c.fill} style={{ transition: "fill 0.22s ease" }} />)}
        <g className="truck" style={{ transform: `translateX(${START + (moved ? gap : 0)}px)`, "--time": `${time}ms` } as CSSProperties}>
          <rect x={-LENGTH / 2} y={ROAD_Y - 1.9} width={LENGTH - 3.2} height="3.8" rx="0.6" fill="rgb(255 255 255 / 0.16)" stroke="#fff" strokeWidth="0.42" />
          <rect x={LENGTH / 2 - 2.7} y={ROAD_Y - 1.7} width="2.7" height="3.4" rx="0.8" fill="#fff" />
        </g>
        {TIMES.map((t, i) => {
          const x = START + v * t;
          return (
            <g key={t} style={{ opacity: step > i ? 1 : 0, transition: "opacity 0.25s ease" }}>
              <line x1={x} x2={x} y1={ROAD_Y + 6} y2={ROWS * PIXEL + 4} stroke={COLOUR[i]} strokeWidth="0.55" />
              <circle cx={x} cy={ROWS * PIXEL + 4} r="1.5" fill={COLOUR[i]} />
            </g>
          );
        })}
        <g fill="#f4f5f7" fontSize="4.1" fontWeight="500">
          <text x={START - 3} y={ROWS * PIXEL + 5.2} textAnchor="end">blue first</text>
          <text x={START + gap + 3} y={ROWS * PIXEL + 5.2} style={{ opacity: step > 2 ? 1 : 0, transition: "opacity 0.3s ease" }}>red, one second later</text>
        </g>
        <g style={{ opacity: step > 2 ? 1 : 0, transition: "opacity 0.3s ease 0.1s" }}>
          {gap > 1 && (
            <g stroke="#fff" strokeWidth="0.4">
              <line x1={START} x2={START + gap} y1={ROWS * PIXEL + 12} y2={ROWS * PIXEL + 12} />
              <line x1={START} x2={START} y1={ROWS * PIXEL + 10.4} y2={ROWS * PIXEL + 13.6} />
              <line x1={START + gap} x2={START + gap} y1={ROWS * PIXEL + 10.4} y2={ROWS * PIXEL + 13.6} />
            </g>
          )}
          <text x={START} y={ROWS * PIXEL + 20.5} fontSize="5.6" fontWeight="560" fill="#fff">{Math.round(gap)} m</text>
        </g>
      </svg>
      <output htmlFor={id}><span>Truck speed</span><strong>{speed} km/h</strong></output>
      <label className="slide" htmlFor={id}>
        <span className="hide">Change the speed of the truck</span>
        <input id={id} type="range" min={0} max={120} step={1} value={speed} style={{ "--part": `${(speed / 120) * 100}%` } as CSSProperties}
          onChange={(e) => { clear(); setTime(0); setStep(3); setMoved(true); setSpeed(Number(e.target.value)); }} />
      </label>
      <button type="button" className="plain" onClick={play}>Drive again</button>
    </div>
  );
}
