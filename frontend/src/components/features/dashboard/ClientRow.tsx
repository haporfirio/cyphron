import { useState } from "react";
import { ChevronDown, Shield, AlertTriangle, Activity, Globe, Lock } from "lucide-react";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import type { DashboardClient } from "@/types";
import { SecurityScoreBadge } from "./SecurityScoreBadge";
import { ExpandedClientView } from "./ExpandedClientView";

function getOverallSeverity(
  health: DashboardClient["health_status"],
): "crit" | "warn" | "ok" {
  const statuses = Object.values(health)
    .filter(Boolean)
    .map((ind) => ind!.status);
  if (statuses.includes("crit")) return "crit";
  if (statuses.includes("warn")) return "warn";
  return "ok";
}

const severityColors: Record<string, string> = {
  ok: "var(--color-status-ok)",
  warn: "var(--color-status-warn)",
  crit: "var(--color-status-crit)",
};

export function ClientRow({ client }: { client: DashboardClient }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const severity = getOverallSeverity(client.health_status);
  const color = severityColors[severity];

  return (
    <Collapsible open={isExpanded} onOpenChange={setIsExpanded} className={isExpanded ? 'xl:col-span-2' : ''}>
      <div
        className={`flex flex-col overflow-hidden bg-bg-card transition-all duration-200 border rounded-xl
          ${isExpanded ? 'border-border-focus shadow-[0_0_20px_rgba(59,130,246,0.1)]' : 'border-border hover:border-border-hover shadow-sm'}`}
      >
        <CollapsibleTrigger className="w-full text-left p-5 cursor-pointer flex flex-col gap-4 relative group">

          {/* TOP ROW: Nome, Ícone Status e Score */}
          <div className="flex items-center justify-between w-full">
            <div className="flex items-center gap-3">
              <div
                className="flex items-center justify-center w-10 h-10 rounded-lg bg-bg-surface border"
                style={{ borderColor: color }}
              >
                {severity === "crit" && <AlertTriangle className="size-5" style={{ color }} />}
                {severity === "warn" && <AlertTriangle className="size-5" style={{ color }} />}
                {severity === "ok" && <Shield className="size-5" style={{ color }} />}
              </div>
              <div>
                <h3 className="font-heading text-lg font-bold text-text-primary leading-none mb-1">
                  {client.name}
                </h3>
                <span className="text-xs text-text-secondary flex items-center gap-1">
                  Ver detalhes do ambiente
                </span>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <SecurityScoreBadge score={client.security_score} />
              <div className={`p-1.5 rounded-md transition-colors ${isExpanded ? 'bg-bg-surface text-text-primary' : 'text-text-secondary group-hover:text-text-primary'}`}>
                <ChevronDown className={`size-5 transition-transform duration-200 ${isExpanded ? 'rotate-180' : ''}`} />
              </div>
            </div>
          </div>

          {/* BOTTOM ROW: Mini Indicadores */}
          <div className="grid grid-cols-4 gap-2 mt-2 pt-4 border-t border-border/50">
            <MiniIndicator
              icon={Activity}
              label="Uptime"
              status={client.health_status.Uptime?.status}
              value={client.health_status.Uptime?.value}
            />
            <MiniIndicator
              icon={Lock}
              label="SSL"
              status={client.health_status.SSL?.status}
              value={client.health_status.SSL?.value}
            />
            <MiniIndicator
              icon={Globe}
              label="Domínio"
              status={client.health_status.Domain?.status}
              value={client.health_status.Domain?.value}
            />
            <MiniIndicator
              icon={Shield}
              label="DNSBL"
              status={client.health_status.Blacklist?.status}
              value={client.health_status.Blacklist?.value}
            />
          </div>

        </CollapsibleTrigger>

        <CollapsibleContent>
          <div className="bg-bg-surface">
            <ExpandedClientView client={client} />
          </div>
        </CollapsibleContent>
      </div>
    </Collapsible>
  );
}

function MiniIndicator({ icon: Icon, label, status, value }: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  status?: string;
  value?: string | null;
}) {
  const colorClass =
    status === "ok" ? "text-status-ok" :
    status === "warn" ? "text-status-warn" :
    status === "crit" ? "text-status-crit" : "text-status-pending";

  return (
    <div className="flex flex-col items-center justify-center p-2 rounded-lg bg-bg-surface border border-border/50">
      <Icon className={`size-3.5 mb-1 ${colorClass}`} />
      <span className="font-mono text-xs font-semibold text-text-primary">
        {value || "--"}
      </span>
      <span className="text-[9px] uppercase tracking-wider text-text-secondary mt-0.5">
        {label}
      </span>
    </div>
  );
}
