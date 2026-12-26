import { useEffect, useRef } from "react";

/** True when the visitor asked the computer for less movement. */
export const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Fast start, soft landing. The same curve as --ease-out in the styles. */
export const settle = (t: number) => 1 - (1 - t) ** 4;

const waiting = new WeakMap<Element, () => void>();
let watcher: IntersectionObserver | null = null;

function watch(): IntersectionObserver {
  watcher ??= new IntersectionObserver((entries) => {
    for (const { isIntersecting, target } of entries) {
      if (!isIntersecting) continue;
      watcher!.unobserve(target);
      target.setAttribute("data-seen", "");
      waiting.get(target)?.();
      waiting.delete(target);
    }
  }, { rootMargin: "99999px 0px -9% 0px" });
  return watcher;
}

/** Marks an element with data-seen the first time it comes into view. The styles do the rest.
    Everything above the screen counts as seen too, so nobody who scrolls fast finds an empty page on the way back. */
export function useSeen<T extends Element>(then?: () => void) {
  const ref = useRef<T>(null);
  const call = useRef(then);
  call.current = then;
  useEffect(() => {
    const target = ref.current;
    if (!target) return;
    waiting.set(target, () => call.current?.());
    watch().observe(target);
    return () => { watcher?.unobserve(target); waiting.delete(target); };
  }, []);
  return ref;
}

/** Runs a drawing loop only while the element is on screen and the page is open. */
export function useLoop<T extends Element>(draw: (now: number) => void) {
  const ref = useRef<T>(null);
  const call = useRef(draw);
  call.current = draw;
  useEffect(() => {
    const target = ref.current;
    if (!target) return;
    if (still()) { call.current(0); return; }
    let handle = 0;
    let near = false;
    const step = (now: number) => { call.current(now); handle = near && !document.hidden ? requestAnimationFrame(step) : 0; };
    const wake = () => { if (!handle && near && !document.hidden) handle = requestAnimationFrame(step); };
    const eye = new IntersectionObserver(([entry]) => { near = entry.isIntersecting; wake(); });
    eye.observe(target);
    document.addEventListener("visibilitychange", wake);
    return () => { near = false; cancelAnimationFrame(handle); eye.disconnect(); document.removeEventListener("visibilitychange", wake); };
  }, []);
  return ref;
}
