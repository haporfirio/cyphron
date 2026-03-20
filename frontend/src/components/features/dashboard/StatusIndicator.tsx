import {
  Hourglass,
  CheckCircle,
  AlertTriangle,
  XCircle,
  type LucideIcon,
} from "lucide-react";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";

type IndicatorStatus = "ok" | "warn" | "crit" | "pending";

interface StatusIndicatorProps {
  status: IndicatorStatus;
  label: string;
}

const iconMap: Record<IndicatorStatus, LucideIcon> = {
  pending: Hourglass,
  ok: CheckCircle,
  warn: AlertTriangle,
  crit: XCircle,
};

const colorMap: Record<IndicatorStatus, string> = {
  pending: "text-[#64748b]",
  ok: "text-[#22c55e]",
  warn: "text-[#f59e0b]",
  crit: "text-[#ef4444]",
};

const tooltipMap: Record<IndicatorStatus, string> = {
  pending: "Monitoramento sera ativado na proxima atualizacao",
  ok: "Status normal",
  warn: "Atencao necessaria",
  crit: "Situacao critica",
};

export function StatusIndicator({ status, label }: StatusIndicatorProps) {
  const Icon = iconMap[status];
  const colorClass = colorMap[status];
  const tooltipText = tooltipMap[status];

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <span
            className={`inline-flex items-center gap-1 ${colorClass}`}
          >
            <Icon className="size-3.5 shrink-0" />
            <span className="text-xs uppercase tracking-[0.05em]">
              {label}
            </span>
          </span>
        </TooltipTrigger>
        <TooltipContent>
          <p>{tooltipText}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
