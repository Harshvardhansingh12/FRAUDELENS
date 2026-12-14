import { cn } from "@/utils/cn";
import type { RiskLevel } from "@/types/api";

interface RiskGaugeProps {
  score: number;
  riskLevel: RiskLevel;
  size?: number;
}

export function RiskGauge({ score, riskLevel, size = 156 }: RiskGaugeProps) {
  const strokeWidth = 12;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const dashOffset = circumference - (clamped / 100) * circumference;

  const colorMap: Record<RiskLevel, { stroke: string; text: string; label: string }> = {
    low: { stroke: "#10B981", text: "text-emerald-400", label: "Low Risk" },
    suspicious: { stroke: "#F59E0B", text: "text-amber-400", label: "Suspicious" },
    high: { stroke: "#EF4444", text: "text-red-400", label: "High Risk" },
    insufficient_evidence: { stroke: "#64748B", text: "text-slate-400", label: "Insufficient Evidence" },
  };

  const theme = colorMap[riskLevel] || colorMap.insufficient_evidence;

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke="rgba(148, 163, 184, 0.18)"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke={theme.stroke}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            strokeLinecap="round"
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-3xl font-extrabold tracking-tight text-text-primary">
            {riskLevel === "insufficient_evidence" ? "N/A" : clamped}
          </span>
          <span className="text-[11px] uppercase tracking-wider text-text-muted">out of 100</span>
        </div>
      </div>
      <span className={cn("mt-2 text-sm font-semibold", theme.text)}>{theme.label}</span>
    </div>
  );
}
