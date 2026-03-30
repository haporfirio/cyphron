import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { getDashboardData } from "@/api/dashboard";
import { ClientRow } from "@/components/features/dashboard/ClientRow";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { AlertTriangle, RefreshCw, ShieldAlert, Activity, Users, ShieldCheck } from "lucide-react";

export function DashboardPage() {
  const { data: clients, isLoading, isError, refetch } = useQuery({
    queryKey: ["dashboard"],
    queryFn: getDashboardData,
    refetchInterval: 60_000,
  });

  const totalClients = clients?.length || 0;

  const criticalClients = clients?.filter(c => {
    return Object.values(c.health_status).some(ind => ind?.status === "crit");
  }).length || 0;

  const avgUptime = clients && totalClients > 0
    ? (clients.reduce((acc, c) => acc + (c.health_status.Uptime?.value ? parseFloat(c.health_status.Uptime.value) : 100), 0) / totalClients).toFixed(2)
    : "100.00";

  return (
    <div className="flex flex-col gap-8 pb-12">
      {/* Header com Big Numbers */}
      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <h1 className="font-heading text-2xl font-semibold text-text-primary tracking-tight">
            Visão Geral
          </h1>
        </div>

        {/* Grid de Estatísticas Globais */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border shadow-sm">
            <div className="flex items-center gap-2 mb-3">
              <Users className="size-4 text-text-secondary" />
              <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Clientes Ativos</span>
            </div>
            <span className="font-heading text-3xl font-bold text-text-primary">{totalClients}</span>
          </div>

          <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border shadow-sm">
            <div className="flex items-center gap-2 mb-3">
              <ShieldAlert className="size-4 text-status-crit" />
              <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Atenção Crítica</span>
            </div>
            <span className={`font-heading text-3xl font-bold ${criticalClients > 0 ? 'text-status-crit' : 'text-status-ok'}`}>
              {criticalClients}
            </span>
          </div>

          <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border shadow-sm">
            <div className="flex items-center gap-2 mb-3">
              <Activity className="size-4 text-status-ok" />
              <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Uptime Médio</span>
            </div>
            <span className="font-mono text-3xl font-bold text-text-primary">{avgUptime}%</span>
          </div>

          <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border shadow-sm relative overflow-hidden">
            <div className="absolute top-0 right-0 w-32 h-32 bg-accent/5 rounded-full blur-2xl -mr-10 -mt-10"></div>
            <div className="flex items-center gap-2 mb-3 relative z-10">
              <ShieldCheck className="size-4 text-accent" />
              <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">Status do Sistema</span>
            </div>
            <span className="font-heading text-xl font-bold text-accent relative z-10 mt-1">AIOps Ativo</span>
          </div>
        </div>
      </div>

      {/* Lista de Clientes */}
      <div>
        <h2 className="font-heading text-xl font-semibold text-text-primary tracking-tight mb-4">
          Monitoramento de Ambientes
        </h2>

        {isLoading ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <Skeleton key={i} className="h-[120px] w-full rounded-xl bg-bg-card border border-border" />
            ))}
          </div>
        ) : isError ? (
          <div className="flex flex-col items-center justify-center py-24 text-center bg-bg-card rounded-xl border border-border">
            <AlertTriangle className="mb-4 size-10 text-status-warn" />
            <h2 className="mb-2 text-xl font-semibold text-text-primary">Erro ao carregar dados</h2>
            <Button variant="secondary" onClick={() => refetch()} className="mt-4 gap-2">
              <RefreshCw className="size-4" /> Tentar novamente
            </Button>
          </div>
        ) : clients && clients.length > 0 ? (
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 items-start">
            {clients.map((client) => (
              <ClientRow key={client.id} client={client} />
            ))}
          </div>
        ) : (
          <div className="flex flex-col items-center justify-center py-24 text-center bg-bg-card rounded-xl border border-border">
            <h2 className="mb-2 font-heading text-xl font-semibold text-text-primary">Nenhum cliente cadastrado</h2>
            <Button asChild className="mt-4 bg-accent text-white hover:bg-accent/90">
              <Link to="/clientes">Adicionar Cliente</Link>
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
