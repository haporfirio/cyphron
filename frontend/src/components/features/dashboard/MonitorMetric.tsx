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
  ok: "text-[#22c55e]",
  warn: "text-[#f59e0b]",
  crit: "text-[#ef4444]",
  pending: "text-[#64748b]",
};

export function MonitorMetric({ icon: Icon, name, status, primaryValue, secondaryText, children }: MonitorMetricProps) {
  const color = statusColorMap[status];

  return (
    <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
      {/* Top row: icon + name */}
      <div className="mb-2 flex items-center gap-2">
        <Icon className={`size-4 shrink-0 ${color}`} />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
          {name}
        </span>
      </div>

      {/* Primary metric value */}
      <div className={`text-xl font-semibold leading-tight ${primaryValue ? color : "text-[#64748b]"}`}>
        {primaryValue ?? "Aguardando primeiro check"}
      </div>

      {/* Secondary detail */}
      {secondaryText && (
        <div className="mt-1 text-xs text-[#94a3b8]">{secondaryText}</div>
      )}

      {/* Sparkline slot (Uptime only) */}
      {children && <div className="mt-2">{children}</div>}
    </div>
  );
}
