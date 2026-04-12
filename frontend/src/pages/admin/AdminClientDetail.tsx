import { useState } from "react";
import { useParams, useNavigate } from "react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getClient, updateClient, deleteClient } from "@/api/clients";
import { ClientForm } from "@/components/features/clients/ClientForm";
import { DeleteConfirmDialog } from "@/components/features/clients/DeleteConfirmDialog";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  ArrowLeft,
  AlertTriangle,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";

export function AdminClientDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const clientId = Number(id);

  const { data: client, isLoading, isError, refetch } = useQuery({
    queryKey: ["client", clientId],
    queryFn: () => getClient(clientId),
    enabled: !isNaN(clientId),
  });

  const [showDeleteDialog, setShowDeleteDialog] = useState(false);

  const updateMutation = useMutation({
    mutationFn: (data: Parameters<typeof updateClient>[1]) =>
      updateClient(clientId, data),
    onSuccess: () => {
      toast.success("Cliente atualizado com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["client", clientId] });
      queryClient.invalidateQueries({ queryKey: ["admin-clients"] });
    },
    onError: () => {
      toast.error("Não foi possível atualizar o cliente.");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteClient(clientId),
    onSuccess: () => {
      toast.success("Cliente removido permanentemente.");
      queryClient.invalidateQueries({ queryKey: ["admin-clients"] });
      navigate("/admin/clientes");
    },
    onError: () => {
      toast.error("Não foi possível remover o cliente.");
    },
  });

  if (isLoading) {
    return (
      <div className="flex flex-col gap-8">
        <div className="flex items-center gap-3">
          <Skeleton className="h-8 w-8 rounded bg-[#1a1f2e]" />
          <Skeleton className="h-8 w-48 rounded bg-[#1a1f2e]" />
        </div>
        <div className="bg-[#0D1117] border border-white/5 rounded-xl p-6">
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-12 w-full rounded bg-[#1a1f2e] mb-3" />
          ))}
        </div>
      </div>
    );
  }

  if (isError || !client) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-center bg-[#0D1117] rounded-xl border border-white/5">
        <AlertTriangle className="mb-4 size-10 text-[#F59E0B]" />
        <h2 className="mb-2 text-xl font-semibold text-white">
          Cliente não encontrado
        </h2>
        <p className="text-sm text-[#94A3B8] mb-4">
          O cliente solicitado não existe ou foi removido.
        </p>
        <Button variant="outline" onClick={() => navigate("/admin/clientes")}>
          <ArrowLeft className="size-4 mr-2" />
          Voltar para clientes
        </Button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => navigate("/admin/clientes")}
            className="text-[#94A3B8] hover:text-white"
          >
            <ArrowLeft className="size-5" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold font-heading text-white">
              {client.name}
            </h1>
            <p className="text-sm text-[#94A3B8]">{client.email}</p>
          </div>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => setShowDeleteDialog(true)}
          className="border-red-500/30 text-red-400 hover:bg-red-500/10 hover:text-red-300"
        >
          <Trash2 className="size-4 mr-2" />
          Remover cliente
        </Button>
      </div>

      {/* Client Form (edit mode — includes all config sections) */}
      <div className="bg-[#0D1117] border border-white/5 rounded-xl p-6">
        <ClientForm
          client={client}
          onSubmit={(data) => updateMutation.mutate(data)}
          onCancel={() => navigate("/admin/clientes")}
          isSubmitting={updateMutation.isPending}
        />
      </div>

      {/* Delete confirmation dialog */}
      <DeleteConfirmDialog
        client={client}
        isOpen={showDeleteDialog}
        onClose={() => setShowDeleteDialog(false)}
        onConfirm={() => deleteMutation.mutate()}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
