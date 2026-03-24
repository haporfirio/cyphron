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
  monitorKey: string;
}

const valueColorMap: Record<IndicatorStatus, string> = {
  pending: "text-[#4a5a6d]",
  ok: "text-[#5DCAA5]",
  warn: "text-[#EF9F27]",
  crit: "text-[#E24B4A]",
};

const tooltipMap: Record<IndicatorStatus, string> = {
  pending: "Monitoramento sera ativado na proxima atualizacao",
  ok: "Status normal",
  warn: "Atencao necessaria",
  crit: "Situacao critica",
};

/** Resolve semantic color for specific label text, overriding status-based default */
function getValueColor(status: IndicatorStatus, label: string): string {
  const upper = label.toUpperCase();
  if (upper === "AGUARDANDO") return "text-[#4a5a6d]";
  if (upper === "FORA DO AR") return "text-[#E24B4A]";
  if (upper === "NORMAL" || upper === "LIMPO") return "text-[#5DCAA5]";
  if (upper === "CRITICO" || upper === "CRÍTICO") return "text-[#E24B4A]";
  if (upper === "ALTO") return "text-[#EF9F27]";

  // Numeric SSL/domain day values
  const days = parseInt(label, 10);
  if (!isNaN(days)) {
    return days < 60 ? "text-[#EF9F27]" : "text-[#5DCAA5]";
  }

  return valueColorMap[status];
}

export function StatusIndicator({ status, label, monitorKey }: StatusIndicatorProps) {
  const valueColor = getValueColor(status, label);
  const tooltipText = tooltipMap[status];
  const isPending = status === "pending";

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <div className="flex flex-col items-center gap-0.5 min-w-[56px]">
            <span className="text-[11px] uppercase tracking-[1px] text-[#4a5a6d] leading-none">
              {monitorKey}
            </span>
            <span
              className={`text-[13px] font-medium leading-tight ${valueColor} ${isPending ? "animate-pending-pulse" : ""}`}
            >
              {label}
            </span>
          </div>
        </TooltipTrigger>
        <TooltipContent>
          <p>{tooltipText}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
