import "@fontsource-variable/figtree/wght.css";
import "@fontsource/instrument-serif/400-italic.css";
import "./styles.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Page } from "./components/Frame";
import { Arrow, Head } from "./components/Type";
import { Link, usePath, useTitle } from "./lib/route";
import { Brief } from "./pages/Brief";
import { Check } from "./pages/Check";
import { Home } from "./pages/Home";
import { Phone } from "./pages/Phone";
import { Pilot, Sheet } from "./pages/Pilot";
import { Proof } from "./pages/Proof";
import { RoadPage } from "./pages/RoadPage";
import { Roads } from "./pages/Roads";

function Lost() {
  useTitle("Page not found");
  return (
    <section className="band"><div className="wrap">
      <Head as="h1" tag="404" title="This road *ends here*"><p>There is no page at this address.</p></Head>
      <div className="row mid"><Link to="/" className="btn">Back to the start<Arrow /></Link></div>
    </div></section>
  );
}

function App() {
  const path = usePath();
  const [, page, id, part] = path.split("/");
  let view = <Lost />;
  if (path === "/") view = <Home />;
  else if (page === "roads" && !id) view = <Roads />;
  else if (page === "roads" && part === "brief") view = <Brief id={id} />;
  else if (page === "roads" && id && !part) view = <RoadPage key={id} id={id} />;
  else if (path === "/check") view = <Check />;
  else if (path === "/proof") view = <Proof />;
  else if (path === "/pilot") view = <Pilot />;
  else if (path === "/pilot/sheet") view = <Sheet />;
  else if (path === "/pilot/phone") view = <Phone />;
  return <Page>{view}</Page>;
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
