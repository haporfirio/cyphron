import { useNavigate } from "react-router";
import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import { Skeleton } from "@/components/ui/skeleton";
import { Checkbox } from "@/components/ui/checkbox";
import { ShieldAlert, Activity, Globe, Lock, Info, FileText } from "lucide-react";
import { SeverityBadge } from "./SeverityBadge";
import type { Alert } from "@/types";

interface AlertListProps {
  alerts: Alert[];
  isLoading?: boolean;
  selectedIds?: Set<number>;
  onToggleSelect?: (id: number) => void;
  selectionMode?: boolean;
}

// Retorna um ícone baseado no tipo de alerta
const getAlertIcon = (type: string, severity: string) => {
  const color = severity === 'critical' ? 'text-status-crit' : severity === 'high' ? 'text-status-warn' : 'text-status-ok';
  if (type.includes('uptime')) return <Activity className={`size-4 ${color}`} />;
  if (type.includes('ssl')) return <Lock className={`size-4 ${color}`} />;
  if (type.includes('domain')) return <Globe className={`size-4 ${color}`} />;
  if (type.includes('cve')) return <ShieldAlert className={`size-4 ${color}`} />;
  if (type.includes('log')) return <FileText className={`size-4 ${color}`} />;
  return <Info className={`size-4 ${color}`} />;
};

export function AlertList({ alerts, isLoading, selectedIds, onToggleSelect, selectionMode }: AlertListProps) {
  const navigate = useNavigate();

  if (isLoading) {
    return (
      <div className="flex flex-col gap-2">
        {[1, 2, 3, 4, 5].map((i) => (
          <Skeleton key={i} className="h-16 w-full rounded-xl bg-bg-card border border-border" />
        ))}
      </div>
    );
  }

  if (alerts.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-center border border-border bg-bg-card rounded-xl border-dashed">
        <ShieldAlert className="size-10 text-status-ok mb-4 opacity-50" />
        <h3 className="mb-2 font-heading text-xl font-semibold text-text-primary">Nenhuma ameaça detectada</h3>
        <p className="text-sm text-text-secondary">O ambiente está seguro. Alertas aparecerão aqui quando necessário.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col border border-border bg-bg-card rounded-xl overflow-hidden shadow-sm">
      {alerts.map((alert, index) => {
        const isSelected = selectedIds?.has(alert.id) ?? false;
        const isLast = index === alerts.length - 1;

        return (
          <div
            key={alert.id}
            className={`group flex w-full items-center gap-4 p-4 text-left transition-all duration-200
              ${!isLast ? 'border-b border-border/50' : ''}
              hover:bg-bg-hover hover:border-border-focus
              ${isSelected ? "bg-accent/5 ring-1 ring-inset ring-accent/50" : ""}
            `}
          >
            {/* Indicador de Não Lido */}
            <div className="w-2 shrink-0 flex justify-center">
              {alert.status === "unread" && (
                <span className="inline-block size-2 rounded-full bg-accent shadow-[0_0_8px_var(--color-accent)] animate-pulse" />
              )}
            </div>

            {selectionMode && (
              <div className="flex shrink-0 items-center mr-2" onClick={(e) => e.stopPropagation()}>
                <Checkbox checked={isSelected} onCheckedChange={() => onToggleSelect?.(alert.id)} />
              </div>
            )}

            <button type="button" className="flex flex-1 min-w-0 items-center gap-4 cursor-pointer" onClick={() => navigate(`/alertas/${alert.id}`)}>
              {/* Ícone */}
              <div className="shrink-0 p-2 rounded-lg bg-bg-surface border border-border group-hover:border-border-hover transition-colors">
                {getAlertIcon(alert.alert_type, alert.severity)}
              </div>

              {/* Tag e Badge (Usando JetBrains Mono) */}
              <div className="flex flex-col items-start gap-1.5 w-32 md:w-40 shrink-0">
                <span className="font-mono text-[11px] font-bold text-text-primary tracking-wider uppercase truncate w-full">
                  {alert.alert_type}
                </span>
                <SeverityBadge severity={alert.severity} />
              </div>

              {/* Textos (Título e Descrição) */}
              <div className="flex flex-col flex-1 min-w-0 items-start text-left">
                <span className="text-sm font-semibold text-text-primary truncate w-full group-hover:text-accent transition-colors">
                  {alert.title || "Alerta de Monitoramento"}
                </span>
                <span className="text-xs text-text-secondary truncate w-full mt-0.5">
                  {alert.description}
                </span>
              </div>

              {/* Tempo */}
              <div className="shrink-0 text-[11px] font-mono text-text-muted text-right hidden md:block w-32">
                {formatDistanceToNow(new Date(alert.created_at), { addSuffix: true, locale: ptBR })}
              </div>
            </button>
          </div>
        );
      })}
    </div>
  );
}
