import type { DashboardClient } from "@/types";

const CIRCUMFERENCE = 119.4; // 2 * Math.PI * 19

function getScoreColor(total: number): string {
  if (total >= 90) return "#22c55e";
  if (total >= 70) return "#00C853";
  if (total >= 50) return "#f59e0b";
  return "#ef4444";
}

interface SecurityScoreBadgeProps {
  score: DashboardClient["security_score"];
}

export function SecurityScoreBadge({ score }: SecurityScoreBadgeProps) {
  if (!score) {
    return null;
  }

  const color = getScoreColor(score.total);
  const offset = CIRCUMFERENCE * (1 - score.total / 100);

  return (
    <div className="relative shrink-0 flex items-center justify-center" style={{ width: "50px", height: "50px" }}>
      <svg
        viewBox="0 0 50 50"
        width="50"
        height="50"
        style={{ transform: "rotate(-90deg)" }}
      >
        {/* Track */}
        <circle
          cx="25"
          cy="25"
          r="19"
          fill="none"
          stroke="rgba(255,255,255,0.06)"
          strokeWidth="3"
        />
        {/* Arc */}
        <circle
          cx="25"
          cy="25"
          r="19"
          fill="none"
          stroke={color}
          strokeWidth="3"
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
        />
      </svg>
      <span
        className="absolute font-mono text-[13px] font-bold leading-none"
        style={{ color }}
      >
        {score.total}
      </span>
    </div>
  );
}
