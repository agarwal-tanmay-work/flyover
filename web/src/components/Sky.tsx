import { useMemo } from "react";
import { useLoop } from "../lib/motion";

/** Orange and blue light, the two colours of a satellite photo that is taken one second apart. */
export const Glow = () => <div className="glow" aria-hidden="true"><i /><i /></div>;

/** A few slow stars. They move a little against the pointer. */
export function Stars({ count = 80 }: { count?: number }) {
  const all = useMemo(() => Array.from({ length: count }, (_, i) => {
    const r = (n: number) => { const v = Math.sin((i + 1) * n) * 43758.5453; return v - Math.floor(v); };
    return { x: r(12.9898), y: r(78.233), size: 0.5 + r(37.719) ** 3 * 1.35, light: 0.22 + r(93.98) * 0.6, depth: 0.25 + r(51.3) * 0.75, beat: r(7.77) * 6.28 };
  }), [count]);
  const lean = useMemo(() => ({ x: 0, y: 0 }), []);
  const canvas = useLoop<HTMLCanvasElement>((now) => {
    const target = canvas.current;
    const ctx = target?.getContext("2d");
    if (!target || !ctx) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const { clientWidth: w, clientHeight: h } = target;
    if (target.width !== Math.round(w * ratio) || target.height !== Math.round(h * ratio)) { target.width = Math.round(w * ratio); target.height = Math.round(h * ratio); }
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, w, h);
    lean.x += ((pointer.x - 0.5) * -26 - lean.x) * 0.04;
    lean.y += ((pointer.y - 0.5) * -18 - lean.y) * 0.04;
    ctx.fillStyle = "#dfeaff";
    for (const s of all) {
      const x = (s.x * w + now * 0.0042 * s.depth + lean.x * s.depth + w) % w;
      const y = (s.y * h - now * 0.0026 * s.depth + lean.y * s.depth + h * 50) % h;
      ctx.globalAlpha = s.light * (0.72 + 0.28 * Math.sin(now * 0.0011 + s.beat));
      ctx.beginPath();
      ctx.arc(x, y, s.size, 0, 7);
      ctx.fill();
    }
  });
  return <canvas ref={canvas} className="stars" aria-hidden="true" />;
}

/** Where the mouse is, from 0 to 1. Cards and stars read it. */
const pointer = { x: 0.5, y: 0.5 };

/** One listener for the whole page: the edge of a card lights up where the pointer is. */
export function followPointer(): () => void {
  if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return () => {};
  const move = (event: PointerEvent) => {
    pointer.x = event.clientX / window.innerWidth;
    pointer.y = event.clientY / window.innerHeight;
    const card = (event.target as Element | null)?.closest?.<HTMLElement>(".card");
    if (!card) return;
    const box = card.getBoundingClientRect();
    card.style.setProperty("--x", `${event.clientX - box.left}px`);
    card.style.setProperty("--y", `${event.clientY - box.top}px`);
  };
  document.addEventListener("pointermove", move, { passive: true });
  return () => document.removeEventListener("pointermove", move);
}
