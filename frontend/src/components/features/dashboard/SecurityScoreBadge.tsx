import type { DashboardClient } from "@/types";

function getScoreColor(total: number): string {
  if (total >= 80) return "#5DCAA5";
  if (total >= 50) return "#EF9F27";
  return "#E24B4A";
}

interface SecurityScoreBadgeProps {
  score: DashboardClient["security_score"];
}

export function SecurityScoreBadge({ score }: SecurityScoreBadgeProps) {
  if (!score) {
    return null;
  }

  const color = getScoreColor(score.total);

  return (
    <span
      className="inline-flex items-center justify-center rounded-full shrink-0 text-[14px] font-medium"
      style={{
        width: "48px",
        height: "48px",
        border: `3px solid ${color}`,
        color: color,
      }}
    >
      {score.total}
    </span>
  );
}
