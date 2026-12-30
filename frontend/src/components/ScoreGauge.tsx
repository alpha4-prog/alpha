const RISK_COLORS: Record<string, string> = {
  low: "#2F7D5A",
  medium: "#D99A1E",
  high: "#E86A33",
  very_high: "#B23A2B",
};

const RISK_LABELS: Record<string, string> = {
  low: "Low risk",
  medium: "Medium risk",
  high: "Higher risk",
  very_high: "Very high risk",
};

export function ScoreGauge({
  score,
  riskBand,
  size = 164,
  label = "MoMo cashflow score",
}: {
  score: number;
  riskBand: string;
  size?: number;
  label?: string;
}) {
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const ratio = Math.max(0, Math.min(1, (score - 300) / 550));
  const color = RISK_COLORS[riskBand] ?? "#173F35";

  return (
    <div className="score-gauge" style={{ width: size }}>
      <div className="score-gauge-ring" style={{ width: size, height: size }}>
        <svg viewBox="0 0 132 132" width={size} height={size} aria-hidden="true">
          <circle cx="66" cy="66" r={radius} fill="none" stroke="rgba(23,63,53,0.12)" strokeWidth="10" />
          <circle
            cx="66"
            cy="66"
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={`${circumference * ratio} ${circumference}`}
            transform="rotate(-90 66 66)"
          />
        </svg>
        <div className="score-gauge-center">
          <strong style={{ color }}>{score}</strong>
          <span>/ 850</span>
        </div>
      </div>
      <span className="score-gauge-label">{label}</span>
      <span className={`score-risk score-risk-${riskBand}`}>{RISK_LABELS[riskBand] ?? riskBand}</span>
    </div>
  );
}
