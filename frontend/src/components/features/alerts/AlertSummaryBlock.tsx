import type { AlertSummary } from "@/types";

interface AlertSummaryBlockProps {
  summary: AlertSummary;
}

const items: { key: keyof AlertSummary; label: string; colorClass: string; borderClass: string }[] = [
  { key: "critical_count", label: "Críticos", colorClass: "text-status-crit", borderClass: "border-status-crit/30 bg-status-crit/5 shadow-[0_0_15px_rgba(239,68,68,0.05)]" },
  { key: "high_count", label: "Altos", colorClass: "text-status-warn", borderClass: "border-status-warn/30 bg-status-warn/5 shadow-[0_0_15px_rgba(245,158,11,0.05)]" },
  { key: "info_count", label: "Info", colorClass: "text-status-ok", borderClass: "border-status-ok/30 bg-status-ok/5" },
  { key: "unread_count", label: "Não Lidos", colorClass: "text-accent", borderClass: "border-accent/30 bg-accent/5" },
  { key: "total_30d", label: "Últimos 30 Dias", colorClass: "text-text-primary", borderClass: "border-border bg-bg-card" },
];

export function AlertSummaryBlock({ summary }: AlertSummaryBlockProps) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
      {items.map((item) => (
        <div key={item.key} className={`rounded-xl border p-5 flex flex-col justify-center items-start transition-colors ${item.borderClass}`}>
          <p className={`font-heading text-4xl font-black leading-none mb-2 ${item.colorClass}`}>
            {summary[item.key]}
          </p>
          <p className="text-[10px] font-bold uppercase tracking-widest text-text-secondary">
            {item.label}
          </p>
        </div>
      ))}
    </div>
  );
}
