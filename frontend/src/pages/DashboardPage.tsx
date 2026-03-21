import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { getDashboardData } from "@/api/dashboard";
import { ClientRow } from "@/components/features/dashboard/ClientRow";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { AlertTriangle, RefreshCw } from "lucide-react";

export function DashboardPage() {
  const { data: clients, isLoading, isError, refetch } = useQuery({
    queryKey: ["dashboard"],
    queryFn: getDashboardData,
    refetchInterval: 60_000,
  });

  return (
    <div>
      <h1 className="mb-12 text-xl font-semibold text-[#e2e8f0]">
        Dashboard
      </h1>

      {isLoading ? (
        <div className="flex flex-col gap-2">
          {[1, 2, 3].map((i) => (
            <Skeleton
              key={i}
              className="h-14 w-full rounded-lg bg-[#1e293b]"
            />
          ))}
        </div>
      ) : isError ? (
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <AlertTriangle className="mb-4 size-10 text-[#f59e0b]" />
          <h2 className="mb-2 text-xl font-semibold text-[#e2e8f0]">
            Erro ao carregar dados
          </h2>
          <p className="mb-6 text-sm text-[#94a3b8]">
            Nao foi possivel conectar ao servidor. Verifique se o backend esta rodando.
          </p>
          <Button variant="secondary" onClick={() => refetch()} className="gap-2">
            <RefreshCw className="size-4" />
            Tentar novamente
          </Button>
        </div>
      ) : clients && clients.length > 0 ? (
        <div className="flex flex-col">
          {clients.map((client) => (
            <ClientRow key={client.id} client={client} />
          ))}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <h2 className="mb-2 text-xl font-semibold text-[#e2e8f0]">
            Nenhum cliente cadastrado
          </h2>
          <p className="mb-6 text-sm text-[#94a3b8]">
            Adicione seu primeiro cliente para comecar o monitoramento.
          </p>
          <Button asChild className="bg-[#3b82f6] text-white hover:bg-[#3b82f6]/90">
            <Link to="/clientes">Adicionar Cliente</Link>
          </Button>
        </div>
      )}
    </div>
  );
}
