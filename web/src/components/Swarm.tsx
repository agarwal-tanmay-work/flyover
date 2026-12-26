import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { Road } from "../lib/data";
import { clock, day, officialPhoto } from "../lib/format";
import { settle, still, useSeen } from "../lib/motion";
import { Chip, sheetSize } from "./Chip";

/** `after` says on which side of the fix a group lies. Before is blue, after is orange. */
export interface Group { label: string; note: string; items: number[]; average: number | null; low: number | null; high: number | null; after?: boolean }

interface Props { road: Road; groups: Group[]; split?: { after: number; text: string }; mini?: boolean }

/** `id` is -1 for a pale dot: a slow vehicle that the satellite missed. */
interface Dot { x: number; y: number; id: number; turn: number; colour: string }

const TOP = 130;
const BOTTOM = 25;
const FALL = 850; // one vehicle needs this long to land
const SPREAD = 1300; // the last one starts this much after the first
const LINES = 700;
const GROUND = "#0b0d10";
const TONE = { before: "#6eaaff", after: "#ff8d55", plain: "#a9c6f5" };
const tone = (g: Group) => (g.after === undefined ? TONE.plain : g.after ? TONE.after : TONE.before);

function sprite(colour: string, r: number, ratio: number, glow: boolean): HTMLCanvasElement {
  const one = document.createElement("canvas");
  const middle = Math.ceil((r + 4) * ratio);
  one.width = one.height = middle * 2;
  const ctx = one.getContext("2d")!;
  if (glow) {
    const halo = ctx.createRadialGradient(middle, middle, r * ratio * 0.5, middle, middle, middle);
    halo.addColorStop(0, `${colour}55`);
    halo.addColorStop(1, `${colour}00`);
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, one.width, one.height);
  }
  ctx.fillStyle = colour;
  ctx.beginPath(); ctx.arc(middle, middle, r * (glow ? 0.86 : 0.8) * ratio, 0, 7); ctx.fill();
  return one;
}

/** Every look of a dot is drawn once and then copied, which is much faster than drawing each dot. */
const looks = new Map<string, HTMLCanvasElement>();

/** The speeds of the vehicles that were missed. Each find stands for some of them, see flyover/missed.py. */
function missed(items: number[], speed: number[], stands?: number[]): number[] {
  if (!stands) return [];
  const out: number[] = [];
  let rest = 0;
  // It is an estimate, so it is spread smoothly over the speeds next to each find.
  const near = (v: number, id: number) => Math.exp(-0.5 * ((v - speed[id]) / 2.5) ** 2) / 6.27;
  for (let v = 36; v <= 99; v++) {
    for (const id of items) if (Math.abs(speed[id] - v) < 9) rest += (stands[id] - 1) * near(v, id);
    for (; rest >= 1; rest--) out.push(v + ((out.length * 0.618) % 1) - 0.5);
  }
  return out;
}

/** Every dot is one real vehicle. Height is its speed. They land in the order in which the satellite saw them. */
export function Swarm({ road, groups, split, mini = false }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const still_ = useRef<HTMLCanvasElement | null>(null); // the finished picture, so that pointing stays fast
  const state = useRef({ seen: false, begun: 0, ended: false });
  const [size, setSize] = useState({ width: 0, height: 0 });
  const [chosen, choose] = useState<Dot | null>(null);
  const { width } = size;
  const height = mini ? size.height : Math.max(400, Math.min(560, width * 0.5));
  const side = mini ? 0 : width < 620 ? 34 : 46;
  const foot = mini ? 0 : 62;
  const head = mini ? 14 : split ? 40 : 14;
  const sheet = useMemo(() => sheetSize(road.vehicles.chip), [road]);
  const at = useCallback((speed: number) => head + ((TOP - Math.min(speed, TOP)) / (TOP - BOTTOM)) * (height - foot - head), [head, height, foot]);

  const dots = useMemo(() => {
    if (!width || !height) return [];
    const lane = (width - side) / groups.length;
    const pale = groups.map((g) => (mini ? [] : missed(g.items, road.vehicles.speed, road.vehicles.stands)));
    const most = Math.max(...groups.map((g, i) => g.items.length + pale[i].length), 1);
    const r = Math.max(1.7, Math.min(4.4, Math.sqrt((lane * height * 0.4) / (most * 7))));
    const out: Dot[] = [];
    // The chart is cut into cells as wide as one dot. Each cell remembers the dots in it, so a free spot is found fast.
    const cell = 2 * r;
    const wide = Math.ceil(width / cell) + 4;
    const taken: (Dot[] | undefined)[] = new Array(wide * (Math.ceil(height / cell) + 8));
    const free = (x: number, y: number) => {
      const at = (Math.floor(y / cell) + 4) * wide + Math.floor(x / cell) + 2;
      for (const row of [at - wide, at, at + wide]) {
        for (let c = row - 1; c <= row + 1; c++) {
          const near = taken[c];
          if (near) for (const d of near) if ((d.x - x) ** 2 + (d.y - y) ** 2 < cell * cell * 0.97) return false;
        }
      }
      return true;
    };
    // Spots around the right height, nearest first. Dots may move up or down a little, so none hides another.
    const spots: [number, number][] = [];
    const across = Math.floor((lane * 0.45) / r);
    for (let i = -across; i <= across; i++) for (let j = -3; j <= 3; j++) spots.push([i * r, j * r * 1.1]);
    spots.sort((p, q) => Math.abs(p[0]) + Math.abs(p[1]) * 3.4 - Math.abs(q[0]) - Math.abs(q[1]) * 3.4);
    groups.forEach((group, g) => {
      const middle = side + lane * (g + 0.5);
      const put = (speed: number, id: number, turn: number) => {
        const y = at(speed);
        const [dx, dy] = spots.find(([sx, sy]) => free(middle + sx, y + sy)) ?? [0, 0];
        const dot = { x: middle + dx, y: y + dy, id, turn, colour: tone(group) };
        const key = (Math.floor(dot.y / cell) + 4) * wide + Math.floor(dot.x / cell) + 2;
        (taken[key] ??= []).push(dot);
        out.push(dot);
      };
      for (const id of [...group.items].sort((p, q) => road.vehicles.speed[p] - road.vehicles.speed[q])) put(road.vehicles.speed[id], id, road.vehicles.day[id]);
      for (const speed of pale[g]) put(speed, -1, Infinity); // outside the real ones, and last
    });
    const days = [...new Set(out.filter((d) => d.id >= 0).map((d) => d.turn))].sort((a, b) => a - b);
    const place = new Map(days.map((d, i) => [d, i / Math.max(1, days.length - 1)]));
    for (const d of out) d.turn = d.id < 0 ? SPREAD : place.get(d.turn)! * SPREAD;
    return Object.assign(out, { r });
  }, [road, groups, width, height, side, at, mini]);

  const paint = useCallback((ctx: CanvasRenderingContext2D, ratio: number, time: number) => {
    const r = (dots as unknown as { r: number }).r ?? 3;
    const lane = (width - side) / groups.length;
    const font = (weight: number, px: number) => `${weight} ${px}px "Figtree Variable", sans-serif`;
    const small = width < 620;
    /** Drops a word when the text is wider than its lane. */
    const short = (text: string) => (ctx.measureText(text).width > lane - 6 ? text.replace(" clear", "").replace(" vehicles", "") : text);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, width, height);
    ctx.textBaseline = "middle";
    if (!mini) {
      for (const speed of [40, 60, 80, 100, 120]) {
        const y = Math.round(at(speed)) + 0.5;
        ctx.strokeStyle = "rgb(255 255 255 / 0.09)";
        ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(side - 4, y); ctx.lineTo(width, y); ctx.stroke();
        ctx.fillStyle = "#abb0b9";
        ctx.font = font(420, small ? 13 : 15);
        ctx.textAlign = "right";
        ctx.fillText(String(speed), side - 10, y + 0.5);
      }
    }
    if (split) {
      const x = Math.round(side + lane * split.after);
      ctx.strokeStyle = "rgb(255 255 255 / 0.55)"; ctx.lineWidth = 1; ctx.setLineDash([5, 5]);
      ctx.beginPath(); ctx.moveTo(x + 0.5, 22); ctx.lineTo(x + 0.5, height - foot + 8); ctx.stroke();
      ctx.setLineDash([]);
      ctx.font = font(520, small ? 13 : 15.5);
      ctx.textAlign = "left"; ctx.fillStyle = "#f4f5f7";
      ctx.fillText(split.text, Math.max(2, Math.min(x - ctx.measureText(split.text).width / 2, width - ctx.measureText(split.text).width - 2)), 9);
    }
    const reach = Math.ceil((r + 4) * ratio) / ratio;
    for (const d of dots) {
      const t = Math.min(1, Math.max(0, (time - d.turn) / FALL));
      if (t <= 0) continue;
      const seen = d.id >= 0;
      const key = `${d.colour} ${r} ${ratio} ${seen}`;
      let look = looks.get(key);
      if (!look) { look = sprite(d.colour, r, ratio, seen); looks.set(key, look); }
      if (!seen) { // it does not fall from the sky, it was never seen
        ctx.globalAlpha = 0.26 * t;
        ctx.drawImage(look, d.x - reach, d.y - reach, reach * 2, reach * 2);
        continue;
      }
      ctx.globalAlpha = Math.min(1, t * 2.5);
      ctx.drawImage(look, d.x - reach, -14 + (d.y + 14) * settle(t) - reach, reach * 2, reach * 2);
    }
    ctx.globalAlpha = 1;
    groups.forEach((group, g) => {
      const middle = side + lane * (g + 0.5);
      if (!mini) {
        ctx.textAlign = "center"; ctx.fillStyle = "#f4f5f7"; ctx.font = font(560, small ? 15 : 18);
        ctx.fillText(group.label, middle, height - 36);
        ctx.fillStyle = "#abb0b9"; ctx.font = font(400, small ? 12.5 : 15);
        ctx.fillText(short(group.note), middle, height - 13);
      }
      const t = Math.min(1, Math.max(0, (time - SPREAD * 0.7 - g * 130) / LINES));
      if (group.average == null || t <= 0) return;
      const y = at(group.average);
      const half = Math.min(lane * 0.44, 150);
      const long = half * settle(t);
      ctx.globalAlpha = Math.min(1, t * 2);
      ctx.lineCap = "round";
      ctx.strokeStyle = GROUND; ctx.lineWidth = 8;
      ctx.beginPath(); ctx.moveTo(middle - long, y); ctx.lineTo(middle + long, y); ctx.stroke();
      ctx.strokeStyle = "#fff"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(middle - long, y); ctx.lineTo(middle + long, y); ctx.stroke();
      const text = `${Math.round(group.average)}`;
      ctx.font = font(600, small ? 17 : 22);
      ctx.textAlign = "center";
      const w = ctx.measureText(text).width + (small ? 16 : 22);
      const tall = small ? 28 : 34;
      const left = middle + long - w;
      ctx.fillStyle = "#fff";
      ctx.beginPath(); ctx.roundRect(left, y - tall / 2, w, tall, tall / 2); ctx.fill();
      ctx.fillStyle = "#0a0c0e";
      ctx.fillText(text, left + w / 2, y + 1);
      ctx.globalAlpha = 1;
    });
  }, [dots, groups, split, mini, width, height, side, foot, at]);

  // Draws the whole picture: nothing before it is seen, the falling, and the finished state.
  const show = useRef<(time: number) => void>(() => {});
  const run = useCallback(() => {
    const now = state.current;
    if (now.ended || still()) { now.ended = true; show.current(Infinity); return 0; }
    if (!now.begun) now.begun = performance.now();
    let handle = 0;
    const loop = (time: number) => {
      const part = time - now.begun;
      if (part > SPREAD + FALL + groups.length * 130 + LINES) { now.ended = true; show.current(Infinity); return; }
      show.current(part);
      handle = requestAnimationFrame(loop);
    };
    handle = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(handle);
  }, [groups.length]);
  const [awake, wake] = useState(false);
  const box = useSeen<HTMLDivElement>(() => wake(true));

  useEffect(() => {
    if (!box.current) return;
    const watch = new ResizeObserver(([entry]) => setSize({ width: Math.floor(entry.contentRect.width), height: Math.floor(entry.contentRect.height) }));
    watch.observe(box.current);
    return () => watch.disconnect();
  }, [box]);

  useEffect(() => {
    const target = canvas.current;
    const ctx = target?.getContext("2d");
    if (!target || !ctx || !width || !height) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 2.5);
    target.width = Math.round(width * ratio);
    target.height = Math.round(height * ratio);
    show.current = (time) => {
      paint(ctx, ratio, time);
      if (time !== Infinity) return;
      const copy = document.createElement("canvas");
      copy.width = target.width; copy.height = target.height;
      copy.getContext("2d")!.drawImage(target, 0, 0);
      still_.current = copy;
    };
    if (!awake) { show.current(-1); return; }
    const stop = run();
    return () => { if (stop) stop(); };
  }, [paint, run, width, height, awake]);

  useEffect(() => {
    const target = canvas.current;
    const ctx = target?.getContext("2d");
    if (!target || !ctx || !still_.current || !state.current.ended) return;
    const ratio = target.width / width;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, target.width, target.height);
    ctx.drawImage(still_.current, 0, 0);
    if (!chosen) return;
    const r = (dots as unknown as { r: number }).r ?? 3;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.fillStyle = GROUND; ctx.beginPath(); ctx.arc(chosen.x, chosen.y, r + 6, 0, 7); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(chosen.x, chosen.y, r + 3, 0, 7); ctx.fill();
  }, [chosen, dots, width]);

  if (mini) return <div className="swarm mini" ref={box}><canvas ref={canvas} style={{ height: "100%" }} aria-hidden="true" /></div>;

  const real = dots.filter((d) => d.id >= 0);
  const pick = (x: number, y: number) => {
    let best: Dot | null = null;
    let near = 26 ** 2;
    for (const d of real) {
      const far = (d.x - x) ** 2 + (d.y - y) ** 2;
      if (far < near) { near = far; best = d; }
    }
    return best;
  };
  const point = (e: React.PointerEvent<HTMLCanvasElement>) => { const b = e.currentTarget.getBoundingClientRect(); choose(pick(e.clientX - b.left, e.clientY - b.top)); };
  const v = road.vehicles;
  const time = chosen ? road.scenes[v.day[chosen.id]].time : "";
  const link = chosen ? officialPhoto(v.lat[chosen.id], v.lon[chosen.id], time) : "";

  return (
    <div className="swarm" ref={box} onPointerLeave={() => choose(null)}>
      <canvas
        ref={canvas} style={{ height: height || 480 }} tabIndex={0} role="img"
        aria-label={`Speeds of ${real.length} vehicles. ${groups.map((g) => (g.average == null ? `${g.label}: ${g.note}` : `${g.label}: average ${Math.round(g.average)} km/h`)).join(". ")}. Use the arrow keys to step through vehicles, Enter opens the photo.`}
        onPointerMove={point} onPointerDown={point}
        onClick={(e) => { if (chosen && (e.nativeEvent as PointerEvent).pointerType === "mouse") window.open(link, "_blank", "noopener"); }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && chosen) window.open(link, "_blank", "noopener");
          const move = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
          if (!move || !real.length) return;
          e.preventDefault();
          const now = chosen ? real.findIndex((d) => d.id === chosen.id) : -1;
          choose(real[(now + move + real.length) % real.length]);
        }}
        onBlur={() => choose(null)}
      />
      {dots.length > real.length && <p className="soft small" style={{ marginTop: 12 }}>Pale dots are slow vehicles that were missed because their light is too faint. FLYOVER works out how many there must be, and the averages count them.</p>}
      {chosen && (
        <div className={v.chip[chosen.id] >= 0 ? "peek" : "peek plainly"} style={{ left: Math.max(150, Math.min(width - 150, chosen.x)), top: Math.max(chosen.y, 150) }}>
          {v.chip[chosen.id] >= 0 && <Chip road={road.id} index={v.chip[chosen.id]} total={sheet} label="Satellite photo of this vehicle" />}
          <div>
            <strong className="num">{Math.round(v.speed[chosen.id])} km/h</strong>
            <span>{day(time)}</span>
            <span>{clock(time)}</span>
            <span>Click for ESA’s photo</span>
          </div>
        </div>
      )}
    </div>
  );
}
