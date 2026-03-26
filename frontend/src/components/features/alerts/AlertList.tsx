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

const severityColorMap: Record<string, { dot: string; border: string; glow: string }> = {
  critical: { dot: "#f03c3c", border: "#f03c3c", glow: "rgba(240,60,60,0.5)" },
  high:     { dot: "#f03c3c", border: "#f03c3c", glow: "rgba(240,60,60,0.5)" },
  info:     { dot: "#1dc87a", border: "#1dc87a", glow: "rgba(29,200,122,0.5)" },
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
            className="h-14 w-full rounded-lg bg-[#0c1228]"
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

  const sevColors = (sev: string) => severityColorMap[sev] ?? { dot: "#6a8099", border: "#6a8099", glow: "rgba(106,128,153,0.5)" };

  return (
    <div className="flex flex-col">
      {alerts.map((alert) => {
        const isSelected = selectedIds?.has(alert.id) ?? false;
        const sev = sevColors(alert.severity);

        return (
          <div
            key={alert.id}
            className={`flex w-full items-center gap-3 border-b bg-[#0c1228] p-4 text-left transition-colors duration-150 hover:bg-[rgba(255,255,255,0.03)] first:rounded-t-lg last:rounded-b-lg last:border-b-0 ${
              isSelected ? "ring-1 ring-[#4d70ff]/50 bg-[#4d70ff]/5" : ""
            }`}
            style={{
              borderColor: "rgba(140, 160, 220, 0.07)",
              borderLeft: `3px solid ${sev.border}`,
            }}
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
                  <span
                    className="inline-block size-2 rounded-full"
                    style={{ backgroundColor: "#4d70ff", boxShadow: "0 0 6px rgba(77,112,255,0.7)" }}
                  />
                )}
              </div>

              {/* Severity dot with glow */}
              <span
                className="inline-block shrink-0 rounded-full"
                style={{
                  width: "8px",
                  height: "8px",
                  backgroundColor: sev.dot,
                  boxShadow: `0 0 6px ${sev.glow}`,
                }}
              />

              {/* Alert type */}
              <span className="shrink-0 text-xs font-bold uppercase tracking-[0.05em] text-white" style={{ fontFamily: "'Fira Sans', sans-serif" }}>
                {alert.alert_type}
              </span>

              {/* Description */}
              <span className="min-w-0 flex-1 truncate text-sm text-[#8fa3b8]">
                {alert.description}
              </span>

              {/* Relative time */}
              <span className="shrink-0 text-xs text-[#6a8099]">
                {formatDistanceToNow(new Date(alert.created_at), {
                  addSuffix: true,
                  locale: ptBR,
                })}
              </span>
            </button>
          </div>
        );
      })}
      {alerts.length > 0 && (
        <div className="list-end-indicator">
          {alerts.length} {alerts.length === 1 ? "alerta" : "alertas"} · todos exibidos
        </div>
      )}
    </div>
  );
}
