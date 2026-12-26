import { Fragment, useEffect, useRef, type CSSProperties, type ReactNode } from "react";
import { settle, still, useSeen } from "../lib/motion";
import { Link } from "../lib/route";

/** Splits "a truck leaves *three dots*" into words and remembers which ones stand between stars. */
function words(line: string): { text: string; serif: boolean }[] {
  let serif = false;
  return line.trim().split(/\s+/).map((raw) => {
    const opens = raw.startsWith("*");
    if (opens) serif = true;
    const word = { text: raw.replace(/\*/g, ""), serif };
    if (raw.indexOf("*", opens ? 1 : 0) >= 0) serif = false;
    return word;
  });
}

/** A heading whose words rise into place. *Stars* set words in the serif, a bar starts a new line. */
export function Title({ text, as: Tag = "h2", className = "", style }: { text: string; as?: "h1" | "h2" | "h3"; className?: string; style?: CSSProperties }) {
  const ref = useSeen<HTMLHeadingElement>();
  let count = 0;
  return (
    <Tag ref={ref} className={`words ${className}`} style={style} aria-label={text.replace(/\*/g, "").replace(/\s*\|\s*/g, " ")}>
      {text.split("|").map((line, l) => (
        <Fragment key={l}>
          <span className="line" aria-hidden="true">
            {words(line).map((word, w) => (
              <Fragment key={w}>{w > 0 && " "}<span className={word.serif ? "w it" : "w"}><span style={{ "--i": count++ } as CSSProperties}>{word.text}</span></span></Fragment>
            ))}
          </span>{" "}
        </Fragment>
      ))}
    </Tag>
  );
}

/** Head of a section: a small tag, a title, one or two sentences. */
export function Head({ tag, title, children, left = false, as = "h2" }: { tag: string; title: string; children?: ReactNode; left?: boolean; as?: "h1" | "h2" }) {
  return (
    <header className={left ? "sec left" : "sec"}>
      <Rise as="p" className="tag">{tag}</Rise>
      <Title text={title} as={as} className={as === "h1" ? "page" : ""} />
      {children && <Rise className="lead stack" i={2}>{children}</Rise>}
    </header>
  );
}

/** Comes up softly when it scrolls into view. `i` lets neighbours follow one after the other. */
export function Rise({ children, className = "", i = 0, as: Tag = "div" }: { children: ReactNode; className?: string; i?: number; as?: "div" | "p" | "li" }) {
  const ref = useSeen<never>();
  return <Tag ref={ref} className={`rise ${className}`} style={{ "--i": i } as CSSProperties}>{children}</Tag>;
}

/** A number that counts up once. The true number is always in the page. */
export function Count({ to, digits = 0, before = "", after = "" }: { to: number; digits?: number; before?: string; after?: string }) {
  const handle = useRef(0);
  const say = (v: number) => before + v.toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits }) + after;
  const ref = useSeen<HTMLSpanElement>(() => {
    const text = ref.current?.firstChild;
    if (!text || still()) return;
    const begun = performance.now();
    const step = (now: number) => {
      const t = Math.min(1, (now - begun) / 1500);
      text.nodeValue = say(to * settle(t));
      if (t < 1) handle.current = requestAnimationFrame(step);
    };
    step(begun);
  });
  useEffect(() => () => cancelAnimationFrame(handle.current), []);
  return <span ref={ref} className="num">{say(to)}</span>;
}

export const Arrow = () => (
  <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M2.5 8h11M9 3.5 13.5 8 9 12.5" /></svg>
);

export function Ring({ to, children }: { to: string; children: ReactNode }) {
  return <Link to={to} className="ring">{children}</Link>;
}
