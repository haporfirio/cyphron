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
import { Activity } from "lucide-react";

export function ExpandedClientView({ client }: { client: DashboardClient }) {
  return (
    <div className="p-6 bg-bg-surface/30 border-t border-border/50">
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">

        {/* Coluna Esquerda: Score */}
        <div className="flex flex-col gap-6 xl:col-span-1">
          {client.security_score && <SecurityScoreCard score={client.security_score} />}
        </div>

        {/* Coluna Central e Direita: Gráficos e Logs */}
        <div className="flex flex-col gap-6 xl:col-span-2">
          <MonitorGrid client={client} />

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {client.log_data && <LogAnalysisBlock logData={client.log_data} clientId={client.id} />}
            {client.cloudflare_data && <CloudflareSection cfData={client.cloudflare_data} />}
          </div>
        </div>
      </div>

      {/* CVE — largura total */}
      <div className="mt-6">
        <CveMonitorBlock cveData={client.cve_data ?? undefined} clientId={client.id} />
      </div>

      {/* Resumo AI — largura total */}
      {(client.ai_summary || client.log_data) && (
        <div className="mt-6">
          <AiSummaryCard summary={client.ai_summary ?? null} clientId={client.id} />
        </div>
      )}

      {/* Footer do Card: Alertas Recentes */}
      <div className="mt-8 pt-6 border-t border-border/50">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="size-4 text-accent" />
          <h4 className="text-xs font-bold uppercase tracking-widest text-text-secondary">
            Últimos Alertas
          </h4>
        </div>
        {!client.recent_alerts?.length ? (
          <p className="text-sm text-text-muted font-mono">Nenhum alerta registrado nas últimas 24h.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {(client.recent_alerts ?? []).slice(0, 3).map((alert) => (
              <div key={alert.id} className="flex flex-col gap-2 p-3 rounded-xl bg-bg-card border border-border shadow-sm hover:border-border-hover transition-colors">
                <div className="flex items-center justify-between">
                  <SeverityBadge severity={alert.severity} size="sm" />
                  <span className="text-[10px] text-text-muted font-mono uppercase">
                    {formatDistanceToNow(new Date(alert.created_at), { addSuffix: true, locale: ptBR })}
                  </span>
                </div>
                <span className="text-sm text-text-primary font-medium line-clamp-2 mt-1">
                  {alert.title}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
