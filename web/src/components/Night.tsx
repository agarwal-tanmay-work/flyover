interface Curve { speed: number[]; times: number[]; low: number[]; high: number[]; dots: number; photos: number }
export interface Night { all: Curve; morning: Curve; evening: Curve; roads: number }

/** How crowded each speed is, compared with speeds no loaded truck drives. */
export function NightChart({ night }: { night: Night }) {
  const { speed, times, low, high } = night.all;
  const W = 620, H = 412, L = 46, B = 66, T = 18, top = 3.5;
  const x = (v: number) => L + ((v - 10) / 120) * (W - L - 8);
  const y = (v: number) => T + (1 - Math.min(v, top) / top) * (H - B - T);
  const soft = "#abb0b9";
  const band = `M${speed.map((s, i) => `${x(s)} ${y(high[i])}`).join("L")}L${[...speed].reverse().map((s, i) => `${x(s)} ${y(low[speed.length - 1 - i])}`).join("L")}Z`;
  const line = `M${speed.map((s, i) => `${x(s)} ${y(times[i])}`).join("L")}`;
  const peak = times.reduce((best, t, i) => (speed[i] > 30 && speed[i] < 70 && t > times[best] ? i : best), 5);
  return (
    <svg className="night" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Radar finds ${times[peak].toFixed(1)} times more moving dots at ${Math.round(speed[peak])} km/h than at speeds above 75 km/h. ${night.all.photos} radar photos of ${night.roads} highways.`}>
      <defs>
        <linearGradient id="nightline" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor="#4c93ff" /><stop offset="0.42" stopColor="#ff8147" /><stop offset="0.66" stopColor="#ff8147" /><stop offset="1" stopColor="#4c93ff" /></linearGradient>
      </defs>
      {[1, 2, 3].map((t) => (
        <g key={t}>
          <line x1={L} x2={W} y1={y(t)} y2={y(t)} stroke="#fff" strokeOpacity={t === 1 ? 0.55 : 0.1} strokeDasharray={t === 1 ? "6 5" : undefined} />
          <text x={L - 10} y={y(t) + 5} fontSize="15" textAnchor="end" fill={soft}>{t}×</text>
        </g>
      ))}
      <path d={band} fill="url(#nightline)" opacity="0.2" />
      <path d={line} fill="none" stroke="url(#nightline)" strokeWidth="9" strokeLinejoin="round" opacity="0.25" />
      <path d={line} fill="none" stroke="url(#nightline)" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={x(speed[peak])} cy={y(times[peak])} r="7" fill="#fff" stroke="#0b0d10" strokeWidth="3" />
      <text x={x(speed[peak]) + 15} y={y(times[peak]) - 12} fontSize="20" fontWeight="560" fill="#fff">{Math.round(speed[peak])} km/h</text>
      <text x={L + 6} y={y(1) + 22} fontSize="15" fill={soft}>1× is empty land</text>
      {[20, 40, 60, 80, 100, 120].map((s) => <text key={s} x={x(s)} y={H - 38} fontSize="15" textAnchor="middle" fill={soft}>{s}</text>)}
      <text x={(L + W) / 2} y={H - 8} fontSize="15" textAnchor="middle" fill={soft}>speed in km/h, {night.all.photos} radar photos of {night.roads} highways</text>
    </svg>
  );
}
