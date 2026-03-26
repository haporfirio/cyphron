import type { AlertSummary } from "@/types";

interface AlertSummaryBlockProps {
  summary: AlertSummary;
}

const items: {
  key: keyof AlertSummary;
  label: string;
  colorClass: string;
}[] = [
  { key: "critical_count", label: "Criticos", colorClass: "text-[#f03c3c]" },
  { key: "high_count", label: "Altos", colorClass: "text-[#f5a31a]" },
  { key: "info_count", label: "Info", colorClass: "text-[#4d70ff]" },
  { key: "unread_count", label: "Nao lidos", colorClass: "text-white" },
  {
    key: "total_30d",
    label: "Ultimos 30 dias",
    colorClass: "text-[#8fa3b8]",
  },
];

export function AlertSummaryBlock({ summary }: AlertSummaryBlockProps) {
  return (
    <div className="grid grid-cols-5 gap-3 max-md:grid-cols-2 max-sm:grid-cols-1">
      {items.map((item) => (
        <div
          key={item.key}
          className="rounded-lg border border-[rgba(140,160,220,0.07)] bg-[#0c1228] p-4"
        >
          <p className={`text-[28px] font-semibold leading-tight ${item.colorClass}`}>
            {summary[item.key]}
          </p>
          <p className="mt-1 text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
            {item.label}
          </p>
        </div>
      ))}
    </div>
  );
}
