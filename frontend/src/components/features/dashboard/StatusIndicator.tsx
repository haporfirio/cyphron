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
  pending: "text-[#6a8099]",
  ok: "text-[#1dc87a]",
  warn: "text-[#f5a31a]",
  crit: "text-[#f03c3c]",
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
  if (upper === "AGUARDANDO") return "text-[#6a8099]";
  if (upper === "FORA DO AR") return "text-[#f03c3c]";
  if (upper === "NORMAL" || upper === "LIMPO") return "text-[#1dc87a]";
  if (upper === "CRITICO" || upper === "CRÍTICO") return "text-[#f03c3c]";
  if (upper === "ALTO") return "text-[#f5a31a]";

  // Numeric SSL/domain day values
  const days = parseInt(label, 10);
  if (!isNaN(days)) {
    return days < 60 ? "text-[#f5a31a]" : "text-[#1dc87a]";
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
            <span
              className="uppercase leading-none"
              style={{ fontSize: "10px", fontWeight: 700, letterSpacing: "0.1em", color: "#8fa3b8", opacity: 0.45, fontFamily: "'Fira Sans', sans-serif" }}
            >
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
