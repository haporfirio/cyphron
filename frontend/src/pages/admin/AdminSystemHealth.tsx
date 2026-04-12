import { useQuery } from "@tanstack/react-query";
import { getSystemHealth } from "@/api/admin";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { RefreshCw, AlertTriangle } from "lucide-react";

export function AdminSystemHealth() {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["admin-system-health"],
    queryFn: getSystemHealth,
    staleTime: 30 * 1000, // 30 seconds -- system health is time-sensitive
  });

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold font-heading text-white">
          Saúde do Sistema
        </h1>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          <RefreshCw className="size-4 mr-2" />
          Atualizar
        </Button>
      </div>

      {/* Loading */}
      {isLoading && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-32 rounded-xl bg-[#0D1117]" />
          ))}
        </div>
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

      {/* Data content */}
      {data && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {/* Card 1: Celery Workers */}
          <div className="bg-[#0D1117] border border-white/5 p-5 rounded-xl">
            <h3 className="text-sm font-bold text-white mb-3">
              Celery Workers
            </h3>
            <div className="flex items-center gap-2 mb-2">
              <span
                className={`inline-block size-2 rounded-full ${
                  data.celery.worker_count > 0
                    ? "bg-[#10B981] animate-pulse"
                    : "bg-[#EF4444]"
                }`}
              />
              <span className="text-sm text-white">
                {data.celery.worker_count > 0 ? "Online" : "Offline"}
              </span>
            </div>
            <div className="space-y-0.5">
              <p className="text-xs text-[#94A3B8]">
                {data.celery.worker_count} worker(s) ativo(s)
              </p>
              <p className="text-xs text-[#94A3B8]">
                {data.celery.active_tasks} task(s) em fila
              </p>
            </div>
            {data.celery.error && (
              <p className="text-xs text-[#EF4444] mt-2">
                Erro ao consultar workers
              </p>
            )}
          </div>

          {/* Card 2: Redis */}
          <div className="bg-[#0D1117] border border-white/5 p-5 rounded-xl">
            <h3 className="text-sm font-bold text-white mb-3">Redis</h3>
            <div className="flex items-center gap-2">
              <span
                className={`inline-block size-2 rounded-full ${
                  data.redis.connected
                    ? "bg-[#10B981] animate-pulse"
                    : "bg-[#EF4444]"
                }`}
              />
              <span className="text-sm text-white">
                {data.redis.connected ? "Conectado" : "Desconectado"}
              </span>
            </div>
          </div>

          {/* Card 3: Beat Schedule */}
          <div className="bg-[#0D1117] border border-white/5 p-5 rounded-xl">
            <h3 className="text-sm font-bold text-white mb-1">
              Beat Schedule
            </h3>
            <p className="text-xs text-[#94A3B8] mb-3">
              {data.beat_schedule.length} tasks agendadas
            </p>
            <div className="space-y-1">
              {data.beat_schedule.slice(0, 10).map((task) => (
                <p key={task} className="text-xs text-[#94A3B8]">
                  - {task}
                </p>
              ))}
              {data.beat_schedule.length > 10 && (
                <p className="text-xs text-[#94A3B8]">
                  ... e {data.beat_schedule.length - 10} mais
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
