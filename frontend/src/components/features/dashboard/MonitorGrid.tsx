import { Activity, ShieldCheck, Globe, ShieldAlert } from "lucide-react";
import type { DashboardClient, MonitorHealthIndicator } from "@/types";
import { MonitorMetric } from "./MonitorMetric";
import { UptimeSparkline } from "./UptimeSparkline";

interface MonitorGridProps {
  client: DashboardClient;
}

function getSecondaryText(indicator: MonitorHealthIndicator, type: "ssl" | "domain" | "blacklist"): string {
  if (indicator.status === "pending") return "";
  const details = indicator.details || {};

  if (type === "ssl" && details.expiry_date) {
    const date = new Date(details.expiry_date as string).toLocaleDateString("pt-BR");
    return `Expira em ${date} (${details.days_remaining} dias)` + (details.issuer ? ` - Emissor: ${details.issuer}` : "");
  }
  if (type === "domain" && details.expiry_date) {
    const date = new Date(details.expiry_date as string).toLocaleDateString("pt-BR");
    return `Expira em ${date} (${details.days_remaining} dias)` + (details.registrar ? ` - Registrador: ${details.registrar}` : "");
  }
  if (type === "blacklist") {
    if (indicator.status === "ok") {
      return "Limpo - Nenhuma listagem detectada";
    }
    const listed = details.listed_count || 0;
    const total = details.lists_checked || 0;
    return `Listado em ${listed} de ${total} listas verificadas`;
  }
  return "";
}

export function MonitorGrid({ client }: MonitorGridProps) {
  const { health_status, sparkline } = client;

  const uptime = health_status.Uptime;
  const ssl = health_status.SSL;
  const domain = health_status.Domain;
  const blacklist = health_status.Blacklist;

  // Uptime secondary: avg response time
  const uptimeSecondary = uptime.status !== "pending" && uptime.details?.avg_response_ms
    ? `Tempo médio de resposta: ${Math.round(uptime.details.avg_response_ms as number)}ms`
    : "";

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      {/* Uptime (top-left) */}
      <MonitorMetric
        icon={Activity}
        name="Uptime"
        status={uptime.status}
        primaryValue={uptime.value || null}
        secondaryText={uptimeSecondary}
      >
        <UptimeSparkline data={sparkline || []} />
      </MonitorMetric>

      {/* SSL (top-right) */}
      <MonitorMetric
        icon={ShieldCheck}
        name="Certificado SSL"
        status={ssl.status}
        primaryValue={ssl.value || null}
        secondaryText={getSecondaryText(ssl, "ssl")}
      />

      {/* Domain (bottom-left) */}
      <MonitorMetric
        icon={Globe}
        name="Domínio"
        status={domain.status}
        primaryValue={domain.value || null}
        secondaryText={getSecondaryText(domain, "domain")}
      />

      {/* Blacklist (bottom-right) */}
      <MonitorMetric
        icon={ShieldAlert}
        name="Blacklist (DNSBL)"
        status={blacklist.status}
        primaryValue={blacklist.value || null}
        secondaryText={getSecondaryText(blacklist, "blacklist")}
      />
    </div>
  );
}
