import { Badge } from "@/components/ui/badge";
import type { AlertSeverity } from "@/types";

interface SeverityBadgeProps {
  severity: AlertSeverity;
  size?: "sm" | "lg";
}

const colorMap: Record<AlertSeverity, string> = {
  critical: "bg-[#ef4444] text-white hover:bg-[#ef4444]/90",
  high: "bg-[#f59e0b] text-white hover:bg-[#f59e0b]/90",
  info: "bg-[#3b82f6] text-white hover:bg-[#3b82f6]/90",
};

const labelMap: Record<AlertSeverity, string> = {
  critical: "Critico",
  high: "Alto",
  info: "Info",
};

export function SeverityBadge({ severity, size = "sm" }: SeverityBadgeProps) {
  const sizeClass = size === "lg" ? "h-7 px-3 text-sm" : "";

  return (
    <Badge
      className={`${colorMap[severity]} ${sizeClass} border-transparent`}
    >
      {labelMap[severity]}
    </Badge>
  );
}
