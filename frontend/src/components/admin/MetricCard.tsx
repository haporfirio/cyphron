import type { ElementType } from "react";
import { TrendingUp, TrendingDown } from "lucide-react";

interface MetricCardProps {
  icon: ElementType;
  label: string;
  value: string | number;
  trend?: { direction: "up" | "down"; text: string };
}

export function MetricCard({ icon: Icon, label, value, trend }: MetricCardProps) {
  return (
    <div className="bg-[#0D1117] border border-white/5 rounded-xl p-5">
      <div className="flex items-center gap-2 mb-3">
        <Icon className="size-4 text-[#94A3B8]" />
        <span className="text-xs uppercase font-bold tracking-wider text-[#94A3B8]">
          {label}
        </span>
      </div>
      <p className="text-[32px] font-bold font-heading text-[#F8FAFC] leading-tight">
        {value}
      </p>
      {trend && (
        <div
          className={`flex items-center gap-1 mt-2 text-xs ${
            trend.direction === "up" ? "text-[#00C853]" : "text-[#EF4444]"
          }`}
        >
          {trend.direction === "up" ? (
            <TrendingUp className="size-3" />
          ) : (
            <TrendingDown className="size-3" />
          )}
          {trend.text}
        </div>
      )}
    </div>
  );
}
