/** Hand-rolled SVG charts — full control, zero chart dependencies.
    Radar supports null values (rendered as gaps, never as 0). */

export function RadarChart({
  labels, series, size = 340,
}: {
  labels: string[];
  series: Array<{ name: string; color: string; values: (number | null)[] }>;
  size?: number;
}) {
  const cx = size / 2, cy = size / 2, R = size / 2 - 34;
  const n = labels.length;
  const angle = (i: number) => (Math.PI * 2 * i) / n - Math.PI / 2;
  const pt = (i: number, v: number) => [cx + Math.cos(angle(i)) * R * v, cy + Math.sin(angle(i)) * R * v];

  const rings = [0.25, 0.5, 0.75, 1.0];

  return (
    <svg viewBox={`0 0 ${size} ${size}`} style={{ width: "100%", maxWidth: size, display: "block", margin: "0 auto" }}>
      {rings.map((r) => (
        <polygon key={r}
          points={labels.map((_, i) => pt(i, r).join(",")).join(" ")}
          fill="none" stroke="rgba(148,178,224,0.12)" strokeWidth="1" />
      ))}
      {labels.map((_, i) => {
        const [x, y] = pt(i, 1);
        return <line key={i} x1={cx} y1={cy} x2={x} y2={y} stroke="rgba(148,178,224,0.12)" strokeWidth="1" />;
      })}
      {series.map((s) => {
        // build path segments, skipping nulls (gap = unavailable evidence)
        const segs: string[] = [];
        let cur: string[] = [];
        s.values.forEach((v, i) => {
          if (v === null || Number.isNaN(v)) {
            if (cur.length) segs.push(cur.join(" "));
            cur = [];
          } else {
            const [x, y] = pt(i, v / 100);
            cur.push(`${cur.length ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`);
          }
        });
        if (cur.length) segs.push(cur.join(" "));
        return (
          <g key={s.name}>
            {segs.map((d, i) => (
              <path key={i} d={d} fill={i === 0 ? `${s.color}22` : "none"}
                stroke={s.color} strokeWidth="1.8" fillOpacity={0.5} />
            ))}
          </g>
        );
      })}
      {labels.map((l, i) => {
        const [x, y] = pt(i, 1.14);
        return (
          <text key={i} x={x} y={y} textAnchor={x > cx + 6 ? "start" : x < cx - 6 ? "end" : "middle"}
            dominantBaseline="middle" fontSize="8.5" fill="#a8b6cc" fontFamily="JetBrains Mono, monospace">
            {l.length > 22 ? l.slice(0, 21) + "…" : l}
          </text>
        );
      })}
    </svg>
  );
}

export function HBar({ label, value, max, color = "#6fa8dc", unit = "", missing }: {
  label: string; value: number | null; max: number; color?: string; unit?: string; missing?: boolean;
}) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "minmax(120px, 1fr) 2fr auto", gap: 10, alignItems: "center", marginBottom: 7 }}>
      <div className="small muted" style={{ fontFamily: "var(--mono)", fontSize: "0.72rem" }}>{label}</div>
      {value === null || missing ? (
        <span className="badge missing">MISSING</span>
      ) : (
        <div className="scorebar"><span style={{ width: `${Math.min(100, (value / max) * 100)}%`, background: color }} /></div>
      )}
      <div className="mono" style={{ fontSize: "0.74rem", minWidth: 64, textAlign: "right" }}>
        {value === null || missing ? "—" : `${value >= 100 ? value.toFixed(0) : value.toFixed(2)}${unit}`}
      </div>
    </div>
  );
}

export function SiteMap({
  sites, highlight, onPick, height = 300,
}: {
  sites: Array<{ id: string; lat: number; lon: number; body: string; name: string }>;
  highlight?: string | null;
  onPick?: (id: string) => void;
  height?: number;
}) {
  // equirectangular projection with the 135-site corpus
  const W = 720, H = height;
  const px = (lon: number) => ((lon + 180) / 360) * W;
  const py = (lat: number) => ((90 - lat) / 180) * H;
  const colors: Record<string, string> = { earth: "#6fa8dc", moon: "#d9d9d2", mars: "#e07a5a" };
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", display: "block" }} role="img"
      aria-label="Equirectangular site map">
      <rect width={W} height={H} fill="#0a0f1a" rx="8" />
      {/* graticule */}
      {[-60, -30, 0, 30, 60].map((la) => (
        <line key={la} x1={0} y1={py(la)} x2={W} y2={py(la)} stroke="rgba(148,178,224,0.09)" />
      ))}
      {[-150, -120, -90, -60, -30, 0, 30, 60, 90, 120, 150].map((lo) => (
        <line key={lo} x1={px(lo)} y1={0} x2={px(lo)} y2={H} stroke="rgba(148,178,224,0.06)" />
      ))}
      <line x1={0} y1={py(0)} x2={W} y2={py(0)} stroke="rgba(148,178,224,0.18)" strokeDasharray="3 4" />
      {sites.map((s) => {
        const c = colors[s.body] ?? "#999";
        const hot = highlight === s.id;
        return (
          <circle key={s.id} cx={px(s.lon)} cy={py(s.lat)} r={hot ? 5.5 : 3}
            fill={hot ? "#d9b26a" : c} fillOpacity={hot ? 1 : 0.75}
            stroke={hot ? "#fff" : "rgba(0,0,0,0.5)"} strokeWidth={hot ? 1.5 : 0.5}
            style={onPick ? { cursor: "pointer" } : undefined}
            onClick={onPick ? () => onPick(s.id) : undefined}>
            <title>{s.id} — {s.name}</title>
          </circle>
        );
      })}
      {["earth", "moon", "mars"].map((b, i) => (
        <g key={b} transform={`translate(${14 + i * 92}, ${H - 12})`}>
          <circle r={4} cy={-4} fill={colors[b]} />
          <text x={9} y={0} fontSize="9" fill="#a8b6cc" fontFamily="JetBrains Mono, monospace"
            textTransform="capitalize">{b}</text>
        </g>
      ))}
    </svg>
  );
}

export function DecisionPlane({
  points, targetLabel,
}: {
  points: Array<{ id: string; S: number | null; H: number | null; top?: boolean }>;
  targetLabel: string;
}) {
  const W = 460, H = 340, m = 44;
  const x = (h: number) => m + (h / 1) * (W - 2 * m);
  const y = (s: number) => H - m - (s / 100) * (H - 2 * m);
  const chance = 36.7944;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", display: "block" }}>
      <rect width={W} height={H} fill="#0a0f1a" rx="8" />
      {/* quadrants */}
      <rect x={x(0.5)} y={y(100)} width={x(1) - x(0.5)} height={y(chance) - y(100)} fill="rgba(127,200,169,0.07)" />
      <rect x={x(0)} y={y(100)} width={x(0.5) - x(0)} height={y(chance) - y(100)} fill="rgba(217,178,106,0.07)" />
      {[0, 0.25, 0.5, 0.75, 1].map((h) => (
        <g key={h}>
          <line x1={x(h)} y1={y(0)} x2={x(h)} y2={y(100)} stroke="rgba(148,178,224,0.12)" />
          <text x={x(h)} y={H - 24} fontSize="8" fill="#6b7a94" textAnchor="middle" fontFamily="JetBrains Mono">{h.toFixed(1)}</text>
        </g>
      ))}
      {[0, 20, 36.7944, 60, 80, 100].map((s) => (
        <g key={s}>
          <line x1={x(0)} y1={y(s)} x2={x(1)} y2={y(s)} stroke={Math.abs(s - chance) < 0.01 ? "rgba(217,178,106,0.5)" : "rgba(148,178,224,0.12)"}
            strokeDasharray={Math.abs(s - chance) < 0.01 ? "4 3" : undefined} />
          <text x={x(0) - 6} y={y(s)} fontSize="8" fill="#6b7a94" textAnchor="end" fontFamily="JetBrains Mono">{s === 36.7944 ? "36.8*" : s}</text>
        </g>
      ))}
      {points.filter((p) => p.S !== null && p.H !== null).map((p) => (
        <circle key={p.id} cx={x(p.H as number)} cy={y(p.S as number)} r={p.top ? 5 : 3}
          fill={p.top ? "#d9b26a" : "#6fa8dc"} fillOpacity={p.top ? 1 : 0.6}>
          <title>{p.id}: S={p.S?.toFixed(1)}, H={p.H?.toFixed(2)}</title>
        </circle>
      ))}
      <text x={W / 2} y={H - 6} fontSize="9" fill="#a8b6cc" textAnchor="middle" fontFamily="JetBrains Mono">suitability H (never fused into S)</text>
      <text x={14} y={18} fontSize="9" fill="#a8b6cc" fontFamily="JetBrains Mono">similarity S — {targetLabel} (* chance line 100/e)</text>
    </svg>
  );
}
