import { picture } from "../lib/live";

const PER_ROW = 20;

/** One real vehicle, cut from the sheet of photos of its road. Each photo is 19 x 19 pixels of 10 m. */
export function Chip({ road, index, total, label }: { road: string; index: number; total: number; label: string }) {
  const rows = Math.ceil(total / PER_ROW);
  const column = index % PER_ROW;
  const row = Math.floor(index / PER_ROW);
  return (
    <div
      className="chip" role="img" aria-label={label}
      style={{
        aspectRatio: "1",
        backgroundImage: `url(${picture("chips", road)})`,
        backgroundSize: `${PER_ROW * 100}% ${rows * 100}%`,
        backgroundPosition: `${(column / (PER_ROW - 1)) * 100}% ${rows > 1 ? (row / (rows - 1)) * 100 : 0}%`,
      }}
    />
  );
}

export const sheetSize = (chips: number[]) => chips.reduce((most, i) => Math.max(most, i + 1), 0);
