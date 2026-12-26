import type { Proofs } from "../lib/data";
import { whole } from "../lib/format";
import { Count, Rise } from "./Type";

/** How many fewer fast vehicles drive within 300 m of a toll gate than on open road, in percent. */
export function fewerAtGates(toll: Proofs["toll"]): number {
  const near = toll.rate.filter((_, i) => toll.edges[i] >= -300 && toll.edges[i] < 300);
  return Math.round((1 - near.reduce((a, b) => a + b, 0) / near.length / toll.open) * 100);
}

/** The brake test at one step: what was measured on average over all roads, and what FLYOVER said. */
export function slowedBy(brakes: Proofs["brakes"], by: number) {
  const rows = brakes.filter((r) => r.slowed === by);
  const sum = (pick: (r: Proofs["brakes"][number]) => number) => rows.reduce((total, r) => total + pick(r), 0);
  return { roads: rows.length, measured: -sum((r) => r.measured) / rows.length, tries: sum((r) => r.tries), slower: sum((r) => r.slower), same: sum((r) => r.same), faster: sum((r) => r.faster) };
}

/** Six tests, told by the instruments that did them. */
export function Witnesses({ proof }: { proof: Proofs }) {
  const { sensors, toll, brakes, direction } = proof;
  const t = sensors.trucks;
  const five = slowedBy(brakes, 5);
  const still = slowedBy(brakes, 0);
  const cards = [
    { big: <><Count to={sensors.who.satellite} /> and {Math.round(sensors.who.sensor)} km/h</>, text: `is how fast trucks and buses drove: read by the satellite, and measured by ${t.stations} road sensors on the same mornings.`, who: "Road sensors in Finland" },
    { big: <Count to={five.measured} digits={1} after=" km/h" />, text: `is what FLYOVER measured when we made all real traffic in the photos of ${five.roads} Indian roads 5 km/h slower.`, who: "The brake test" },
    { big: <Count to={fewerAtGates(toll)} after="%" />, text: `fewer fast vehicles within 300 metres of ${toll.gates} toll gates. Nobody had told the software where the gates are.`, who: "Toll gates in India" },
    { big: <><Count to={t.found} /> of {t.passed}</>, text: `trucks were found one by one while they passed the Finnish sensors. Pure luck would give ${t.luck}.`, who: "Truck by truck" },
    { big: <>{direction.right} of {direction.checks}</>, text: "times the satellite’s own building plan told us, in advance, which way the traffic would seem to move.", who: "The design of the satellite" },
    { big: <>{whole(still.tries - still.slower - still.faster)} of {still.tries}</>, text: "invented fixes, on days when nothing had happened, got no false alarm.", who: "Fixes that never happened" },
  ];
  return (
    <div className="witness">
      {cards.map((c, i) => (
        <Rise key={c.who} i={i % 3}><div className="card"><p className="big" style={{ margin: 0, color: "var(--ink)" }}>{c.big}</p><p>{c.text}</p><footer>{c.who}</footer></div></Rise>
      ))}
    </div>
  );
}
