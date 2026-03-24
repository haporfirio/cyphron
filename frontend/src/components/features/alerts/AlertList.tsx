import { useNavigate } from "react-router";
import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import { Skeleton } from "@/components/ui/skeleton";
import type { Alert } from "@/types";

interface AlertListProps {
  alerts: Alert[];
  isLoading?: boolean;
}

const severityColorMap: Record<string, string> = {
  critical: "bg-[#E24B4A]",
  high: "bg-[#EF9F27]",
  info: "bg-[#0066FF]",
};

export function AlertList({ alerts, isLoading }: AlertListProps) {
  const navigate = useNavigate();

  if (isLoading) {
    return (
      <div className="flex flex-col gap-1">
        {[1, 2, 3, 4, 5].map((i) => (
          <Skeleton
            key={i}
            className="h-14 w-full rounded-lg bg-[#0D1630]"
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
        <p className="text-sm text-[#6b7a8d]">
          Alertas aparecerao aqui quando o monitoramento detectar problemas.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-1">
      {alerts.map((alert) => (
        <button
          key={alert.id}
          type="button"
          className="flex w-full items-center gap-3 border-b border-[#1a2844] bg-[#0D1630] p-4 text-left transition-colors duration-200 hover:bg-[#111E3A] first:rounded-t-lg last:rounded-b-lg last:border-b-0"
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
            className={`inline-block size-2 shrink-0 rounded-full ${severityColorMap[alert.severity] ?? "bg-[#6b7a8d]"}`}
          />

          {/* Alert type */}
          <span className="shrink-0 text-xs font-bold uppercase tracking-[0.05em] text-white">
            {alert.alert_type}
          </span>

          {/* Description */}
          <span className="min-w-0 flex-1 truncate text-sm text-[#6b7a8d]">
            {alert.description}
          </span>

          {/* Relative time */}
          <span className="shrink-0 text-xs text-[#6b7a8d]">
            {formatDistanceToNow(new Date(alert.created_at), {
              addSuffix: true,
              locale: ptBR,
            })}
          </span>
        </button>
      ))}
    </div>
  );
}
