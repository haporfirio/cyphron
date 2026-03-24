import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";

interface MonitorMetricProps {
  icon: LucideIcon;
  name: string;
  status: "ok" | "warn" | "crit" | "pending";
  primaryValue: string | null;
  secondaryText?: string;
  children?: ReactNode;
}

const statusColorMap: Record<string, string> = {
  ok: "text-[#5DCAA5]",
  warn: "text-[#EF9F27]",
  crit: "text-[#E24B4A]",
  pending: "text-[#4a5a6d]",
};

export function MonitorMetric({ icon: Icon, name, status, primaryValue, secondaryText, children }: MonitorMetricProps) {
  const color = statusColorMap[status];

  return (
    <div className="rounded-lg border border-[#1a2844] bg-[#0D1630] p-4">
      {/* Top row: icon + name */}
      <div className="mb-2 flex items-center gap-2">
        <Icon className={`size-4 shrink-0 ${color}`} />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#6b7a8d]">
          {name}
        </span>
      </div>

      {/* Primary metric value */}
      <div className={`text-xl font-semibold leading-tight ${primaryValue ? color : "text-[#4a5a6d]"}`}>
        {primaryValue ?? "Aguardando primeiro check"}
      </div>

      {/* Secondary detail */}
      {secondaryText && (
        <div className="mt-1 text-xs text-[#6b7a8d]">{secondaryText}</div>
      )}

      {/* Sparkline slot (Uptime only) */}
      {children && <div className="mt-2">{children}</div>}
    </div>
  );
}
