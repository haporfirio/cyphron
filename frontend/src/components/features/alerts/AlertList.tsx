import { useNavigate } from "react-router";
import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import { Skeleton } from "@/components/ui/skeleton";
import { Checkbox } from "@/components/ui/checkbox";
import type { Alert } from "@/types";

interface AlertListProps {
  alerts: Alert[];
  isLoading?: boolean;
  selectedIds?: Set<number>;
  onToggleSelect?: (id: number) => void;
  selectionMode?: boolean;
}

const severityColorMap: Record<string, string> = {
  critical: "bg-[#E24B4A]",
  high: "bg-[#EF9F27]",
  info: "bg-[#0066FF]",
};

export function AlertList({
  alerts,
  isLoading,
  selectedIds,
  onToggleSelect,
  selectionMode,
}: AlertListProps) {
  const navigate = useNavigate();

  if (isLoading) {
    return (
      <div className="flex flex-col gap-1">
        {[1, 2, 3, 4, 5].map((i) => (
          <Skeleton
            key={i}
            className="h-14 w-full rounded-lg bg-[#141f35]"
          />
        ))}
      </div>
    );
  }

  if (alerts.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-center">
        <h3 className="mb-2 text-xl font-semibold text-white">
          Nenhum alerta
        </h3>
        <p className="text-sm text-[#8fa3b8]">
          Alertas aparecerao aqui quando o monitoramento detectar problemas.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-1">
      {alerts.map((alert) => {
        const isSelected = selectedIds?.has(alert.id) ?? false;

        return (
          <div
            key={alert.id}
            className={`flex w-full items-center gap-3 border-b border-[#283d58] bg-[#141f35] p-4 text-left transition-colors duration-200 hover:bg-[#1b2b42] first:rounded-t-lg last:rounded-b-lg last:border-b-0 ${
              isSelected ? "ring-1 ring-[#0066FF]/50 bg-[#0066FF]/5" : ""
            }`}
          >
            {/* Checkbox — only shown in selection mode */}
            {selectionMode && (
              <div
                className="flex shrink-0 items-center"
                onClick={(e) => e.stopPropagation()}
              >
                <Checkbox
                  checked={isSelected}
                  onCheckedChange={() => onToggleSelect?.(alert.id)}
                />
              </div>
            )}

            {/* Clickable area for navigation */}
            <button
              type="button"
              className="flex min-w-0 flex-1 items-center gap-3"
              onClick={() => navigate(`/alertas/${alert.id}`)}
            >
              {/* Unread dot */}
              <div className="flex w-3 shrink-0 justify-center">
                {alert.status === "unread" && (
                  <span className="inline-block size-2 rounded-full bg-[#0066FF]" />
                )}
              </div>

              {/* Severity circle */}
              <span
                className={`inline-block size-2 shrink-0 rounded-full ${severityColorMap[alert.severity] ?? "bg-[#8fa3b8]"}`}
              />

              {/* Alert type */}
              <span className="shrink-0 text-xs font-bold uppercase tracking-[0.05em] text-white">
                {alert.alert_type}
              </span>

              {/* Description */}
              <span className="min-w-0 flex-1 truncate text-sm text-[#8fa3b8]">
                {alert.description}
              </span>

              {/* Relative time */}
              <span className="shrink-0 text-xs text-[#8fa3b8]">
                {formatDistanceToNow(new Date(alert.created_at), {
                  addSuffix: true,
                  locale: ptBR,
                })}
              </span>
            </button>
          </div>
        );
      })}
    </div>
  );
}
