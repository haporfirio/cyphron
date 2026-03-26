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
  pending: "text-[#6a8099]",
};

export function MonitorMetric({ icon: Icon, name, status, primaryValue, secondaryText, children }: MonitorMetricProps) {
  const color = statusColorMap[status];

  return (
    <div className="rounded-lg border border-[#283d58] bg-[#141f35] p-4">
      {/* Top row: icon + name */}
      <div className="mb-2 flex items-center gap-2">
        <Icon className={`size-4 shrink-0 ${color}`} />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
          {name}
        </span>
      </div>

      {/* Primary metric value */}
      <div className={`text-xl font-semibold leading-tight ${primaryValue ? color : "text-[#6a8099]"}`}>
        {primaryValue ?? "Aguardando primeiro check"}
      </div>

      {/* Secondary detail */}
      {secondaryText && (
        <div className="mt-1 text-xs text-[#8fa3b8]">{secondaryText}</div>
      )}

      {/* Sparkline slot (Uptime only) */}
      {children && <div className="mt-2">{children}</div>}
    </div>
  );
}
