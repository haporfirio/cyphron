import { useQuery } from "@tanstack/react-query";
import { getAdminMetrics } from "@/api/admin";
import { MetricCard } from "@/components/admin/MetricCard";
import { SubscriptionBadge } from "@/components/admin/SubscriptionBadge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Users,
  DollarSign,
  UserPlus,
  CreditCard,
  RefreshCw,
  AlertTriangle,
  BarChart3,
} from "lucide-react";
import {
  ResponsiveContainer,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { format } from "date-fns";

const PIE_COLORS = [
  "hsl(var(--chart-1))",
  "hsl(var(--chart-2))",
  "hsl(var(--chart-3))",
  "hsl(var(--chart-4))",
  "hsl(var(--chart-5))",
];

export function AdminMetrics() {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["admin-metrics"],
    queryFn: getAdminMetrics,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold font-heading text-white">
          Métricas da Plataforma
        </h1>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          <RefreshCw className="size-4 mr-2" />
          Atualizar
        </Button>
      </div>

      {/* Loading */}
      {isLoading && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
            {[1, 2, 3, 4].map((i) => (
              <Skeleton key={i} className="h-24 rounded-xl bg-[#0D1117]" />
            ))}
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <Skeleton className="h-[360px] rounded-xl bg-[#0D1117]" />
            <Skeleton className="h-[360px] rounded-xl bg-[#0D1117]" />
          </div>
        </>
      )}

      {/* Error */}
      {isError && (
        <div className="flex flex-col items-center justify-center py-24 text-center bg-[#0D1117] rounded-xl border border-white/5">
          <AlertTriangle className="mb-4 size-10 text-[#F59E0B]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Erro ao carregar dados
          </h2>
          <p className="text-sm text-[#94A3B8] mb-4">
            Não foi possível carregar os dados. Verifique sua conexão e tente
            novamente.
          </p>
          <Button variant="outline" onClick={() => refetch()} className="gap-2">
            <RefreshCw className="size-4" /> Tentar novamente
          </Button>
        </div>
      )}

      {/* Empty state */}
      {data && data.total_clients === 0 && (
        <div className="flex flex-col items-center justify-center py-24 text-center bg-[#0D1117] rounded-xl border border-white/5">
          <BarChart3 className="mb-4 size-10 text-[#475569]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Sem dados suficientes
          </h2>
          <p className="text-sm text-[#94A3B8]">
            As métricas aparecerão quando houver clientes ativos na plataforma.
          </p>
        </div>
      )}

      {/* Data content */}
      {data && data.total_clients > 0 && (
        <>
          {/* Metric cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
            <MetricCard
              icon={Users}
              label="TOTAL CLIENTES"
              value={data.total_clients}
            />
            <MetricCard
              icon={DollarSign}
              label="MRR ESTIMADO"
              value={data.mrr_display}
            />
            <MetricCard
              icon={UserPlus}
              label="NOVOS (30D)"
              value={data.recent_signups_30d}
            />
            <MetricCard
              icon={CreditCard}
              label="PLANOS ATIVOS"
              value={data.active_plans_count}
            />
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* MRR Trend */}
            <div className="bg-[#0D1117] border border-white/5 rounded-xl p-5">
              <h3 className="text-sm font-bold text-[#94A3B8] uppercase tracking-wider mb-4">
                MRR Trend
              </h3>
              <div className="h-[360px] flex items-center justify-center">
                <p className="text-sm text-[#475569]">
                  Dados de tendência disponíveis após 2+ meses
                </p>
              </div>
            </div>

            {/* Plan Distribution */}
            <div className="bg-[#0D1117] border border-white/5 rounded-xl p-5">
              <h3 className="text-sm font-bold text-[#94A3B8] uppercase tracking-wider mb-4">
                Distribuição de Planos
              </h3>
              <div className="h-[360px]">
                {data.plan_distribution.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={data.plan_distribution}
                        dataKey="count"
                        nameKey="plan_name"
                        cx="50%"
                        cy="50%"
                        outerRadius={120}
                        label={((props: unknown) => {
                          const p = props as {
                            plan_name?: string
                            count?: number
                          }
                          return `${p.plan_name ?? ""}: ${p.count ?? 0}`
                        }) as unknown as undefined}
                      >
                        {data.plan_distribution.map((_, index) => (
                          <Cell
                            key={`cell-${index}`}
                            fill={PIE_COLORS[index % PIE_COLORS.length]}
                          />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0D1117",
                          border: "1px solid rgba(255,255,255,0.05)",
                          borderRadius: "8px",
                        }}
                        itemStyle={{ color: "#F8FAFC" }}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex items-center justify-center h-full">
                    <p className="text-sm text-[#475569]">
                      Nenhum plano ativo
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Recent signups table */}
          {data.recent_clients.length > 0 && (
            <div className="bg-[#0D1117] border border-white/5 rounded-xl p-5">
              <h3 className="text-sm font-bold text-[#94A3B8] uppercase tracking-wider mb-4">
                Signups Recentes
              </h3>
              <Table>
                <TableHeader>
                  <TableRow className="border-b border-white/5 hover:bg-transparent">
                    <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                      Empresa
                    </TableHead>
                    <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                      Email
                    </TableHead>
                    <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                      Data
                    </TableHead>
                    <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                      Status
                    </TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.recent_clients.map((client) => (
                    <TableRow
                      key={client.id}
                      className="border-b border-white/5 hover:bg-[#0f172a]"
                    >
                      <TableCell className="text-white font-medium">
                        {client.name}
                      </TableCell>
                      <TableCell className="text-[#94A3B8]">
                        {client.email}
                      </TableCell>
                      <TableCell className="text-[#94A3B8]">
                        {format(new Date(client.created_at), "dd/MM/yyyy")}
                      </TableCell>
                      <TableCell>
                        <SubscriptionBadge status={client.setup_status} />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </>
      )}
    </div>
  );
}
