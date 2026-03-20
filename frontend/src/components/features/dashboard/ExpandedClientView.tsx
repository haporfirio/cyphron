import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import type { DashboardClient } from "@/types";
import { StatusIndicator } from "./StatusIndicator";
import { SeverityBadge } from "@/components/features/alerts/SeverityBadge";

interface ExpandedClientViewProps {
  client: DashboardClient;
}

export function ExpandedClientView({ client }: ExpandedClientViewProps) {
  const indicators = Object.entries(client.health_status) as [
    string,
    { status: "ok" | "warn" | "crit" | "pending"; label: string },
  ][];

  return (
    <div className="border-t border-[#334155] p-6">
      {/* Indicadores section */}
      <div className="mb-6">
        <h4 className="mb-3 text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
          Indicadores
        </h4>
        <div className="grid grid-cols-2 gap-4">
          {indicators.map(([key, indicator]) => (
            <StatusIndicator
              key={key}
              status={indicator.status}
              label={indicator.label}
            />
          ))}
        </div>
      </div>

      {/* Alertas Recentes section */}
      <div>
        <h4 className="mb-3 text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
          Alertas Recentes
        </h4>
        {!client.recent_alerts?.length ? (
          <p className="text-sm text-[#94a3b8]">
            Nenhum alerta registrado
          </p>
        ) : (
          <div className="flex flex-col gap-2">
            {(client.recent_alerts ?? []).slice(0, 3).map((alert) => (
              <div
                key={alert.id}
                className="flex items-center gap-3 text-sm"
              >
                <SeverityBadge severity={alert.severity} size="sm" />
                <span className="flex-1 truncate text-[#e2e8f0]">
                  {alert.title}
                </span>
                <span className="shrink-0 text-xs text-[#94a3b8]">
                  {formatDistanceToNow(new Date(alert.created_at), {
                    addSuffix: true,
                    locale: ptBR,
                  })}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
