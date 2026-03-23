import type { DashboardClient } from "@/types";

const LEVEL_COLORS: Record<string, string> = {
  critical: "#ef4444",
  low: "#f97316",
  medium: "#f59e0b",
  high: "#22c55e",
  excellent: "#0066FF",
};

interface SecurityScoreBadgeProps {
  score: DashboardClient["security_score"];
}

export function SecurityScoreBadge({ score }: SecurityScoreBadgeProps) {
  if (!score) {
    return (
      <span className="px-2 py-0.5 text-xs text-[#64748b]">&mdash;</span>
    );
  }

  const bgColor = LEVEL_COLORS[score.level] ?? "#64748b";

  return (
    <span
      className="inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium text-white"
      style={{ backgroundColor: bgColor }}
    >
      {score.total}
    </span>
  );
}
