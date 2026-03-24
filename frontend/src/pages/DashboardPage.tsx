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
      <h1 className="mb-5 text-[20px] font-medium text-white">
        Dashboard
      </h1>

      {isLoading ? (
        <div className="flex flex-col gap-2">
          {[1, 2, 3].map((i) => (
            <Skeleton
              key={i}
              className="h-[72px] w-full rounded-[10px] bg-[#0D1630]"
            />
          ))}
        </div>
      ) : isError ? (
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <AlertTriangle className="mb-4 size-10 text-[#EF9F27]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Erro ao carregar dados
          </h2>
          <p className="mb-6 text-sm text-[#6b7a8d]">
            Nao foi possivel conectar ao servidor. Verifique se o backend esta rodando.
          </p>
          <Button variant="secondary" onClick={() => refetch()} className="gap-2">
            <RefreshCw className="size-4" />
            Tentar novamente
          </Button>
        </div>
      ) : clients && clients.length > 0 ? (
        <div className="flex flex-col gap-2">
          {clients.map((client) => (
            <ClientRow key={client.id} client={client} />
          ))}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <h2 className="mb-2 text-xl font-semibold text-white">
            Nenhum cliente cadastrado
          </h2>
          <p className="mb-6 text-sm text-[#6b7a8d]">
            Adicione seu primeiro cliente para comecar o monitoramento.
          </p>
          <Button asChild className="bg-[#0066FF] text-white hover:bg-[#0066FF]/90">
            <Link to="/clientes">Adicionar Cliente</Link>
          </Button>
        </div>
      )}
    </div>
  );
}
