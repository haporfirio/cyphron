import { Badge } from "@/components/ui/badge";
import type { AlertSeverity } from "@/types";

interface SeverityBadgeProps {
  severity: AlertSeverity;
  size?: "sm" | "lg";
}

const colorMap: Record<AlertSeverity, string> = {
  critical: "bg-[#E24B4A] text-white hover:bg-[#E24B4A]/90",
  high: "bg-[#EF9F27] text-white hover:bg-[#EF9F27]/90",
  info: "bg-[#0066FF] text-white hover:bg-[#0066FF]/90",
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
