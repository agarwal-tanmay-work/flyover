import { useEffect, useRef, useState, type CSSProperties } from "react";
import type { Pass, RoadRow } from "../lib/data";
import { clock, day, nextFlyover } from "../lib/format";
import { still } from "../lib/motion";
import { Glow } from "./Sky";
import { Count } from "./Type";

export interface OpeningPhoto { src: string; width: number; height: number; road: number; time: string; place: string; vehicles: { x: number; y: number; speed: number }[] }

const WAIT = 1150; // the satellite has to arrive first
const SWEEP = 1500; // one colour runs down the picture
const LAG = 620; // the next colour starts this much later
const COLOURS = ["#5a9bff", "#35d07f", "#ff5a4a"];

/** Days, hours, minutes and seconds until the satellite is above this road again. */
function Countdown({ passes }: { passes: Pass[] }) {
  const [now, tick] = useState(Date.now);
  useEffect(() => { const t = setInterval(() => tick(Date.now()), 1000); return () => clearInterval(t); }, []);
  const next = nextFlyover(passes, now);
  if (!next) return null;
  const left = Math.max(0, Math.floor((next.when.getTime() - now) / 1000));
  const parts = [[Math.floor(left / 86400), "d"], [Math.floor(left / 3600) % 24, "h"], [Math.floor(left / 60) % 60, "min"], [left % 60, "s"]] as const;
  return (
    <>
      <span>Next flyover of this road, by {next.satellite}</span>
      <div><strong>{parts.map(([n, unit], i) => <span key={unit} style={{ display: "inline", fontSize: "inherit", color: "inherit" }}>{i > 0 && " "}{i ? String(n).padStart(2, "0") : n}<small style={{ fontSize: "0.56em", marginLeft: 2, color: "#bfc4cc" }}>{unit}</small></span>)}</strong></div>
      <span style={{ marginTop: 6 }}>{day(next.when.toISOString())}, {clock(next.when.toISOString())}</span>
    </>
  );
}

/**
 * The real photo, painted the way the satellite takes it: blue first, then green, then red, each one
 * half a second behind. Nothing is simulated. The vehicles fall apart into dots because they moved.
 */
export function Opening({ photo, roads, lit }: { photo?: OpeningPhoto; roads?: RoadRow[]; lit: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const low = useRef<HTMLDivElement>(null);
  const [begun, setBegun] = useState(0);
  const [done, finish] = useState(false);
  const [frame, setFrame] = useState({ left: 0, top: 0, scale: 1, width: 0 });

  useEffect(() => {
    const target = canvas.current;
    const ctx = target?.getContext("2d");
    if (!target || !ctx || !photo || !lit) return;
    let stop = false;
    let handle = 0;
    let cleanup = () => {};
    const picture = new Image();
    picture.src = photo.src;

    const layers = () => {
      const source = document.createElement("canvas");
      source.width = photo.width; source.height = photo.height;
      const s = source.getContext("2d", { willReadFrequently: true })!;
      s.drawImage(picture, 0, 0);
      const all = s.getImageData(0, 0, photo.width, photo.height);
      return [2, 1, 0].map((channel) => {
        const one = document.createElement("canvas");
        one.width = photo.width; one.height = photo.height;
        const data = new ImageData(photo.width, photo.height);
        for (let i = 0; i < all.data.length; i += 4) { data.data[i + channel] = all.data[i + channel]; data.data[i + 3] = 255; }
        one.getContext("2d")!.putImageData(data, 0, 0);
        return one;
      });
    };

    const place = () => {
      const width = target.offsetWidth;
      const height = target.offsetHeight;
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      target.width = Math.round(width * ratio);
      target.height = Math.round(height * ratio);
      const scale = Math.max(width / photo.width, (height * 0.62) / photo.height);
      const cards = target.parentElement?.querySelector<HTMLElement>(".stats")?.offsetHeight ?? 110;
      const road = cards + (width < 700 ? 44 : 52); // the road runs just below the four cards
      const next = { scale, left: (width - photo.width * scale) / 2, top: road - photo.road * scale, width };
      if (low.current) low.current.style.top = `${road + (width < 700 ? 50 : 74)}px`;
      setFrame(next);
      return { ...next, height, ratio };
    };

    picture.onload = () => {
      if (stop) return;
      const colours = layers();
      let where = place();
      const start = performance.now() + WAIT;
      let last = 0;
      const paint = (now: number) => {
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.globalCompositeOperation = "source-over";
        ctx.fillStyle = "#0a0c0f";
        ctx.fillRect(0, 0, target.width, target.height);
        ctx.imageSmoothingEnabled = false;
        ctx.globalCompositeOperation = "lighter";
        const { ratio, scale, left, top, height } = where;
        colours.forEach((layer, i) => {
          const part = Math.min(1, Math.max(0, (now - start - i * LAG) / SWEEP));
          if (part <= 0) return;
          const edge = height * ratio * part;
          ctx.save();
          ctx.beginPath();
          ctx.rect(0, 0, target.width, edge);
          ctx.clip();
          ctx.drawImage(layer, left * ratio, top * ratio, photo.width * scale * ratio, photo.height * scale * ratio);
          ctx.restore();
          if (part < 1) {
            const trail = 130 * ratio;
            const light = ctx.createLinearGradient(0, edge - trail, 0, edge);
            light.addColorStop(0, `${COLOURS[i]}00`);
            light.addColorStop(1, `${COLOURS[i]}66`);
            ctx.fillStyle = light;
            ctx.fillRect(0, edge - trail, target.width, trail);
            ctx.fillStyle = COLOURS[i];
            ctx.fillRect(0, edge - 2 * ratio, target.width, 2 * ratio);
          }
        });
        const started = colours.filter((_, i) => now >= start + i * LAG).length;
        if (started !== last) { last = started; setBegun(started); }
        return now > start + SWEEP + 2 * LAG;
      };
      let ended = still();
      const loop = (now: number) => {
        if (stop) return;
        if (paint(now)) { ended = true; finish(true); } else handle = requestAnimationFrame(loop);
      };
      if (ended) { paint(Infinity); finish(true); } else handle = requestAnimationFrame(loop);
      // The box changes when fonts arrive or the window is resized. Draw again at the new size.
      const watch = new ResizeObserver(() => { where = place(); paint(ended ? Infinity : performance.now()); });
      watch.observe(target);
      cleanup = () => watch.disconnect();
    };
    return () => { stop = true; cancelAnimationFrame(handle); cleanup(); };
  }, [photo, lit, Boolean(roads)]);

  if (!photo || !roads) return <div className="wrap stage"><Glow /><div className="panel" /></div>;
  const total = roads.reduce((sum, r) => sum + r.count, 0);
  const days = roads.reduce((sum, r) => sum + r.days, 0);
  const here = roads.find((r) => photo.place.startsWith(r.ref) && photo.place.includes(r.name.split(",")[0]));
  const shown = photo.vehicles.map((v) => ({ x: frame.left + v.x * frame.scale, y: frame.top + v.y * frame.scale, speed: v.speed }))
    .filter((v) => v.x > 24 && v.x < frame.width - 112)
    .sort((a, b) => a.x - b.x)
    .filter((v, i, all) => all.slice(0, i).every((w) => Math.abs(w.x - v.x) >= 118));

  return (
    <div className="wrap stage">
      <Glow />
      <div className="panel">
        <canvas ref={canvas} role="img" aria-label={`Satellite photo of the ${photo.place}. Moving vehicles show up as red, green and blue dots.`} />
        <div className="stats">
          <div className="stat"><span>Trucks and buses</span><div><strong><Count to={total} /></strong><em className="fact" style={{ fontStyle: "normal" }}>one by one</em></div></div>
          <div className="stat"><span>Highway stretches</span><div><strong><Count to={roads.length} /></strong><em className="fact" style={{ fontStyle: "normal" }}>{new Set(roads.map((r) => r.state)).size} states</em></div></div>
          <div className="stat"><span>Clear mornings read</span><div><strong><Count to={days} /></strong><em className="fact" style={{ fontStyle: "normal" }}>back to 2018</em></div></div>
          <div className="stat"><span>Price of the photos</span><div><strong>₹0</strong><em className="fact" style={{ fontStyle: "normal" }}>free and open</em></div></div>
        </div>
        <div className={`tags${done ? " on" : ""}`} aria-hidden="true">
          {shown.map((v, i) => <span key={v.x} className="speed num" style={{ left: v.x, top: v.y, "--i": i } as CSSProperties}>{v.speed} km/h</span>)}
        </div>
        <div className="low" ref={low}>
          <div className="stat">
            <span>A real photo: {photo.place}, {day(photo.time)}</span>
            <ol className="order">
              {(["Blue first", "Green, half a second later", "Red, one second later"] as const).map((name, i) => (
                <li key={name} className={begun > i ? "on" : ""} style={{ "--c": COLOURS[i] } as CSSProperties}>{name}</li>
              ))}
            </ol>
          </div>
          {here && <div className="stat"><Countdown passes={here.next} /></div>}
        </div>
      </div>
    </div>
  );
}
