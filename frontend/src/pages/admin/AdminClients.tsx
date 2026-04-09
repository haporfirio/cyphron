import { useQuery } from "@tanstack/react-query";
import { getAdminClients } from "@/api/admin";
import { SubscriptionBadge } from "@/components/admin/SubscriptionBadge";
import { SendCheckoutButton } from "@/components/admin/SendCheckoutButton";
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
import { RefreshCw, AlertTriangle, Users } from "lucide-react";
import { format } from "date-fns";

export function AdminClients() {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["admin-clients"],
    queryFn: getAdminClients,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold font-heading text-white">
          Clientes
        </h1>
        <Button variant="outline" size="sm" onClick={() => refetch()}>
          <RefreshCw className="size-4 mr-2" />
          Atualizar
        </Button>
      </div>

      {/* Loading */}
      {isLoading && (
        <div className="bg-[#0D1117] border border-white/5 rounded-xl p-5">
          <div className="flex flex-col gap-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <Skeleton key={i} className="h-12 w-full rounded bg-[#1a1f2e]" />
            ))}
          </div>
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
            Nao foi possivel carregar os dados. Verifique sua conexao e tente
            novamente.
          </p>
          <Button variant="outline" onClick={() => refetch()} className="gap-2">
            <RefreshCw className="size-4" /> Tentar novamente
          </Button>
        </div>
      )}

      {/* Empty state */}
      {data && data.length === 0 && (
        <div className="flex flex-col items-center justify-center py-24 text-center bg-[#0D1117] rounded-xl border border-white/5">
          <Users className="mb-4 size-10 text-[#475569]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Nenhum cliente cadastrado
          </h2>
          <p className="text-sm text-[#94A3B8]">
            Convide seu primeiro cliente pelo painel de convites para comecar.
          </p>
        </div>
      )}

      {/* Data content */}
      {data && data.length > 0 && (
        <div className="bg-[#0D1117] border border-white/5 rounded-xl">
          <Table>
            <TableHeader>
              <TableRow className="border-b border-white/5 hover:bg-transparent">
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Empresa
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Plano
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Status
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Desde
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Acoes
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((client) => (
                <TableRow
                  key={client.id}
                  className="border-b border-white/5 hover:bg-[#0f172a]"
                >
                  <TableCell className="text-white font-medium">
                    {client.name}
                  </TableCell>
                  <TableCell className="text-[#94A3B8]">
                    {client.plan_name || "Sem plano"}
                  </TableCell>
                  <TableCell>
                    <SubscriptionBadge status={client.subscription_status} />
                  </TableCell>
                  <TableCell className="text-[#94A3B8]">
                    {format(new Date(client.created_at), "dd/MM/yyyy")}
                  </TableCell>
                  <TableCell>
                    <SendCheckoutButton
                      clientId={client.id}
                      clientEmail={client.email}
                    />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
