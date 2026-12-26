import { useId, useState, type ReactNode } from "react";

/** Questions that open one at a time. */
export function Asks({ items }: { items: { ask: string; say: ReactNode }[] }) {
  const [open, setOpen] = useState<number | null>(0);
  const id = useId();
  return (
    <div className="asks">
      {items.map(({ ask, say }, i) => (
        <div key={ask}>
          <h3 style={{ font: "inherit" }}>
            <button type="button" aria-expanded={open === i} aria-controls={`${id}-${i}`} onClick={() => setOpen(open === i ? null : i)}>{ask}<span className="cross" aria-hidden="true" /></button>
          </h3>
          <div id={`${id}-${i}`} className={open === i ? "fold open" : "fold"}><div><p>{say}</p></div></div>
        </div>
      ))}
    </div>
  );
}
