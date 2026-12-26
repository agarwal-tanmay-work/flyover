import { useEffect, type ReactNode } from "react";
import { Link, usePath } from "../lib/route";
import { followPointer } from "./Sky";

/** FLYOVER with an O that has moved while the photo was taken. */
export function Mark() {
  return (
    <Link to="/" className="mark" aria-label="FLYOVER, home">
      FLY
      <svg viewBox="0 0 28 24" aria-hidden="true">
        <circle cx="10.4" cy="12" r="8.6" stroke="#ff5a4a" />
        <circle cx="14" cy="12" r="8.6" stroke="#35d07f" />
        <circle cx="17.6" cy="12" r="8.6" stroke="#4c93ff" />
      </svg>
      VER
    </Link>
  );
}

const PAGES = [["/roads", "Roads", ""], ["/proof", "Proof", ""], ["/pilot", "Pilot", "far"]] as const;

export function Header() {
  const path = usePath();
  const here = (to: string) => (path === to || path.startsWith(`${to}/`) ? "page" : undefined);
  return (
    <header className="head">
      <div className="wrap">
        <Mark />
        <nav className="nav" aria-label="Pages">
          {PAGES.map(([to, name, kind]) => <Link key={to} to={to} className={kind} aria-current={here(to)}>{name}</Link>)}
          <Link to="/check" className="btn slim" aria-current={here("/check")}>Check a road</Link>
        </nav>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="foot">
      <div className="wrap foot-in">
        <div className="stack">
          <Mark />
          <p className="measure">An entry for the Road Safety Hackathon 2027 by Tanmay Agarwal. Not a government service. It cannot read number plates and is not meant for fines.</p>
          <nav aria-label="More pages">
            <Link to="/roads">Roads</Link><Link to="/check">Check a road</Link><Link to="/proof">Proof</Link><Link to="/pilot">Pilot</Link>
          </nav>
        </div>
        <div className="stack">
          <p>
            Contains modified Copernicus Sentinel data 2018 to 2026, read through Microsoft Planetary Computer. Roads from OpenStreetMap contributors.
            Buildings from ESA WorldCover 2021. Road sensors from Fintraffic / digitraffic.fi, CC BY 4.0. Outline of India from DataMeet, as drawn by the Survey of India.
          </p>
          <p>The three-dot effect was found by earlier researchers. <Link to="/proof#credit">See who did what.</Link></p>
        </div>
      </div>
    </footer>
  );
}

export function Page({ children }: { children: ReactNode }) {
  useEffect(followPointer, []);
  return (
    <>
      <a className="skip" href="#main">Skip to the content</a>
      <Header />
      <main id="main" tabIndex={-1} style={{ outline: "none" }}>{children}</main>
      <Footer />
    </>
  );
}

export function Waiting({ height = 320 }: { height?: number }) {
  return <div className="skeleton" style={{ height }} role="status" aria-label="Loading" />;
}

export function Problem({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div className="wrong stack" role="alert">
      <p>{message}</p>
      {retry && <button className="btn slim" onClick={retry}>Try again</button>}
    </div>
  );
}
