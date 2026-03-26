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
  ok: "text-[#1dc87a]",
  warn: "text-[#f5a31a]",
  crit: "text-[#f03c3c]",
  pending: "text-[#6a8099]",
};

export function MonitorMetric({ icon: Icon, name, status, primaryValue, secondaryText, children }: MonitorMetricProps) {
  const color = statusColorMap[status];

  return (
    <div
      className="rounded-lg p-4"
      style={{
        background: "#090d1f",
        border: "1px solid rgba(140, 160, 220, 0.07)",
        boxShadow: "0 1px 8px rgba(0, 0, 15, 0.4)",
      }}
    >
      {/* Top row: icon + name */}
      <div className="mb-2 flex items-center gap-2">
        <Icon className={`size-4 shrink-0 ${color}`} />
        <span
          className="uppercase text-[#8fa3b8]"
          style={{ fontSize: "10px", fontWeight: 700, letterSpacing: "0.1em", opacity: 0.45 }}
        >
          {name}
        </span>
      </div>

      {/* Primary metric value */}
      <div
        className={`text-xl font-bold leading-tight ${primaryValue ? color : "text-[#6a8099]"}`}
        style={{ fontFamily: "'Fira Code', monospace" }}
      >
        {primaryValue ?? "Aguardando"}
      </div>

      {/* Secondary detail */}
      {secondaryText && (
        <div className="mt-1 text-xs text-[#6a8099]">{secondaryText}</div>
      )}

      {/* Sparkline slot (Uptime only) */}
      {children && <div className="mt-2">{children}</div>}
    </div>
  );
}
