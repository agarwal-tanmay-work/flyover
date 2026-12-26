import { useEffect, useSyncExternalStore, type AnchorHTMLAttributes, type MouseEvent } from "react";
import { flushSync } from "react-dom";
import { still } from "./motion";

const EVENT = "flyover:route";

function subscribe(done: () => void) {
  window.addEventListener("popstate", done);
  window.addEventListener(EVENT, done);
  return () => {
    window.removeEventListener("popstate", done);
    window.removeEventListener(EVENT, done);
  };
}

export const usePath = () => useSyncExternalStore(subscribe, () => window.location.pathname.replace(/\/+$/, "") || "/");

export const useQuery = () => useSyncExternalStore(subscribe, () => window.location.search);

export function go(to: string) {
  if (to === window.location.pathname + window.location.search) return;
  const change = () => {
    window.history.pushState(null, "", to);
    flushSync(() => window.dispatchEvent(new Event(EVENT)));
    const id = to.split("#")[1];
    if (id) document.getElementById(id)?.scrollIntoView();
    else window.scrollTo(0, 0);
    document.getElementById("main")?.focus({ preventScroll: true });
  };
  if (typeof document.startViewTransition === "function" && !still()) document.startViewTransition(change);
  else change();
}

export function Link({ to, onClick, ...rest }: { to: string } & AnchorHTMLAttributes<HTMLAnchorElement>) {
  const click = (event: MouseEvent<HTMLAnchorElement>) => {
    onClick?.(event);
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    go(to);
  };
  return <a href={to} onClick={click} {...rest} />;
}

export function useTitle(title: string) {
  useEffect(() => {
    document.title = title ? `${title} | FLYOVER` : "FLYOVER: truck speeds on Indian highways, read from satellite photos";
  }, [title]);
}
