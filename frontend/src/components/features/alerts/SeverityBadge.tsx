import type { AlertSeverity } from "@/types";

interface SeverityBadgeProps {
  severity: AlertSeverity;
  size?: "sm" | "lg";
}

const styleMap: Record<AlertSeverity, string> = {
  critical: "bg-status-crit/10 text-status-crit border-status-crit/20 shadow-[0_0_10px_rgba(239,68,68,0.15)]",
  high: "bg-status-warn/10 text-status-warn border-status-warn/20 shadow-[0_0_10px_rgba(245,158,11,0.15)]",
  info: "bg-status-ok/10 text-status-ok border-status-ok/20 shadow-[0_0_10px_rgba(16,185,129,0.15)]",
};

const labelMap: Record<AlertSeverity, string> = {
  critical: "Crítico",
  high: "Alto",
  info: "Info",
};

export function SeverityBadge({ severity, size = "sm" }: SeverityBadgeProps) {
  const classes = styleMap[severity] ?? styleMap.info;
  const sizeClasses = size === "lg"
    ? "h-7 px-3 text-xs"
    : "h-5 px-2 text-[9px]";

  return (
    <span className={`inline-flex items-center justify-center rounded border font-mono font-semibold uppercase tracking-[0.1em] ${classes} ${sizeClasses}`}>
      {labelMap[severity]}
    </span>
  );
}
