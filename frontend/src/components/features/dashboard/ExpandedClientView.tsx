import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import type { DashboardClient } from "@/types";
import { MonitorGrid } from "./MonitorGrid";
import { SeverityBadge } from "@/components/features/alerts/SeverityBadge";
import { CveMonitorBlock } from "./CveMonitorBlock";
import { LogAnalysisBlock } from "./LogAnalysisBlock";
import { CloudflareSection } from "./CloudflareSection";
import { AiSummaryCard } from "./AiSummaryCard";
import { SecurityScoreCard } from "./SecurityScoreCard";

interface ExpandedClientViewProps {
  client: DashboardClient;
}

export function ExpandedClientView({ client }: ExpandedClientViewProps) {
  return (
    <div className="p-6" style={{ borderTop: "1px solid rgba(140, 160, 220, 0.07)" }}>
      {/* Security Score — most prominent metric */}
      {client.security_score && (
        <div className="mb-6">
          <SecurityScoreCard score={client.security_score} />
        </div>
      )}

      {/* Monitor Grid replaces old indicator grid */}
      <div className="mb-6">
        <MonitorGrid client={client} />
      </div>

      {/* CVE Monitor Block */}
      <div className="mb-6">
        <CveMonitorBlock cveData={client.cve_data} clientId={client.id} />
      </div>

      {/* Log Analysis Block (conditional on log_data) */}
      {client.log_data && (
        <div className="mb-6">
          <LogAnalysisBlock logData={client.log_data} clientId={client.id} />
        </div>
      )}

      {/* Cloudflare Section (conditional on cloudflare_data) */}
      {client.cloudflare_data && (
        <div className="mb-6">
          <CloudflareSection cfData={client.cloudflare_data} />
        </div>
      )}

      {/* AI Summary Card (conditional on ai_summary or log_data) */}
      {(client.ai_summary || client.log_data) && (
        <div className="mb-6">
          <AiSummaryCard summary={client.ai_summary ?? null} clientId={client.id} />
        </div>
      )}

      {/* Alertas Recentes section */}
      <div>
        <h4 className="mb-3 text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
          Alertas Recentes
        </h4>
        {!client.recent_alerts?.length ? (
          <p className="text-sm text-[#8fa3b8]">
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
                <span className="flex-1 truncate text-white">
                  {alert.title}
                </span>
                <span className="shrink-0 text-xs text-[#8fa3b8]">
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
