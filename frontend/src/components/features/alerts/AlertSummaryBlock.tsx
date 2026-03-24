import type { AlertSummary } from "@/types";

interface AlertSummaryBlockProps {
  summary: AlertSummary;
}

const items: {
  key: keyof AlertSummary;
  label: string;
  colorClass: string;
}[] = [
  { key: "critical_count", label: "Criticos", colorClass: "text-[#E24B4A]" },
  { key: "high_count", label: "Altos", colorClass: "text-[#EF9F27]" },
  { key: "info_count", label: "Info", colorClass: "text-[#0066FF]" },
  { key: "unread_count", label: "Nao lidos", colorClass: "text-white" },
  {
    key: "total_30d",
    label: "Ultimos 30 dias",
    colorClass: "text-[#6b7a8d]",
  },
];

export function AlertSummaryBlock({ summary }: AlertSummaryBlockProps) {
  return (
    <div className="grid grid-cols-5 gap-3 max-md:grid-cols-2 max-sm:grid-cols-1">
      {items.map((item) => (
        <div
          key={item.key}
          className="rounded-lg border border-[#1a2844] bg-[#0D1630] p-4"
        >
          <p className={`text-[28px] font-semibold leading-tight ${item.colorClass}`}>
            {summary[item.key]}
          </p>
          <p className="mt-1 text-xs uppercase tracking-[0.05em] text-[#6b7a8d]">
            {item.label}
          </p>
        </div>
      ))}
    </div>
  );
}
