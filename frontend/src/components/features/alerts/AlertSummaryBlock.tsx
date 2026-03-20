import type { AlertSummary } from "@/types";

interface AlertSummaryBlockProps {
  summary: AlertSummary;
}

const items: {
  key: keyof AlertSummary;
  label: string;
  colorClass: string;
}[] = [
  { key: "critical_count", label: "Criticos", colorClass: "text-[#ef4444]" },
  { key: "high_count", label: "Altos", colorClass: "text-[#f59e0b]" },
  { key: "info_count", label: "Info", colorClass: "text-[#3b82f6]" },
  { key: "unread_count", label: "Nao lidos", colorClass: "text-[#e2e8f0]" },
  {
    key: "total_30d",
    label: "Ultimos 30 dias",
    colorClass: "text-[#94a3b8]",
  },
];

export function AlertSummaryBlock({ summary }: AlertSummaryBlockProps) {
  return (
    <div className="grid grid-cols-5 gap-3 max-md:grid-cols-2 max-sm:grid-cols-1">
      {items.map((item) => (
        <div
          key={item.key}
          className="rounded-lg border border-[#334155] bg-[#1e293b] p-4"
        >
          <p className={`text-[28px] font-semibold leading-tight ${item.colorClass}`}>
            {summary[item.key]}
          </p>
          <p className="mt-1 text-xs uppercase tracking-[0.05em] text-[#94a3b8]">
            {item.label}
          </p>
        </div>
      ))}
    </div>
  );
}
