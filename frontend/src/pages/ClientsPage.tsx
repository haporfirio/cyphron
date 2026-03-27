import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  listClients,
  getClient,
  createClient,
  updateClient,
  deleteClient,
} from "@/api/clients";
import { ApiError } from "@/lib/api-client";
import { ClientList } from "@/components/features/clients/ClientList";
import { ClientForm } from "@/components/features/clients/ClientForm";
import { DeleteConfirmDialog } from "@/components/features/clients/DeleteConfirmDialog";
import { OnboardingWizard } from "@/components/features/clients/OnboardingWizard";
import { Button } from "@/components/ui/button";
import type { ClientListItem } from "@/types";

type ViewMode = "list" | "create" | "edit" | "onboarding";

export function ClientsPage() {
  const queryClient = useQueryClient();
  const [viewMode, setViewMode] = useState<ViewMode>("list");
  const [editingClientId, setEditingClientId] = useState<number | null>(null);
  const [deletingClient, setDeletingClient] = useState<ClientListItem | null>(
    null,
  );

  // List clients
  const { data: clients, isLoading: isLoadingList } = useQuery({
    queryKey: ["clients"],
    queryFn: listClients,
  });

  // Fetch single client for edit
  const { data: editingClient, isLoading: isLoadingClient } = useQuery({
    queryKey: ["client", editingClientId],
    queryFn: () => getClient(editingClientId!),
    enabled: editingClientId !== null && viewMode === "edit",
  });

  // Create mutation
  const createMutation = useMutation({
    mutationFn: createClient,
    onSuccess: () => {
      toast.success("Cliente cadastrado com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["clients"] });
      setViewMode("list");
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 409) {
        toast.error("Ja existe um cliente com este nome.");
      } else {
        toast.error("Erro ao salvar cliente. Tente novamente.");
      }
    },
  });

  // Update mutation
  const updateMutation = useMutation({
    mutationFn: (data: Parameters<typeof updateClient>[1]) =>
      updateClient(editingClientId!, data),
    onSuccess: () => {
      toast.success("Alteracoes salvas com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["clients"] });
      queryClient.invalidateQueries({ queryKey: ["client", editingClientId] });
      setViewMode("list");
      setEditingClientId(null);
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 409) {
        toast.error("Ja existe um cliente com este nome.");
      } else {
        toast.error("Erro ao salvar cliente. Tente novamente.");
      }
    },
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: () => deleteClient(deletingClient!.id),
    onSuccess: () => {
      toast.success("Cliente removido com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["clients"] });
      setDeletingClient(null);
    },
    onError: () => {
      toast.error("Erro ao remover cliente. Tente novamente.");
    },
  });

  function handleEdit(id: number) {
    setEditingClientId(id);
    setViewMode("edit");
  }

  function handleDelete(client: ClientListItem) {
    setDeletingClient(client);
  }

  function handleCancelForm() {
    setViewMode("list");
    setEditingClientId(null);
  }

  // Onboarding wizard view (per D-01: separate flow from create)
  if (viewMode === "onboarding") {
    return (
      <div>
        <h1 className="mb-5 text-[20px] font-medium text-white">
          Onboarding de Cliente
        </h1>
        <OnboardingWizard
          onComplete={() => {
            queryClient.invalidateQueries({ queryKey: ["clients"] });
            queryClient.invalidateQueries({ queryKey: ["dashboard"] });
            setViewMode("list");
          }}
          onCancel={handleCancelForm}
        />
      </div>
    );
  }

  // Create view
  if (viewMode === "create") {
    return (
      <div>
        <h1 className="mb-5 text-[20px] font-medium text-white">
          Adicionar Cliente
        </h1>
        <div className="mx-auto max-w-lg">
          <ClientForm
            client={null}
            onSubmit={(data) => createMutation.mutate(data)}
            onCancel={handleCancelForm}
            isSubmitting={createMutation.isPending}
          />
        </div>
      </div>
    );
  }

  // Edit view
  if (viewMode === "edit") {
    return (
      <div>
        <h1 className="mb-5 text-[20px] font-medium text-white">
          Editar Cliente
        </h1>
        <div className="mx-auto max-w-lg">
          {isLoadingClient || !editingClient ? (
            <div className="flex flex-col gap-4">
              <div className="h-10 animate-pulse rounded bg-[#0c1228]" />
              <div className="h-10 animate-pulse rounded bg-[#0c1228]" />
              <div className="h-10 animate-pulse rounded bg-[#0c1228]" />
            </div>
          ) : (
            <ClientForm
              client={editingClient}
              onSubmit={(data) => updateMutation.mutate(data)}
              onCancel={handleCancelForm}
              isSubmitting={updateMutation.isPending}
            />
          )}
        </div>
      </div>
    );
  }

  // List view
  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-[22px] font-medium text-white">Clientes</h1>
        <Button
          className="bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90 rounded-lg px-5 py-2"
          onClick={() => setViewMode("onboarding")}
        >
          Adicionar Cliente
        </Button>
      </div>

      {!isLoadingList && (!clients || clients.length === 0) ? (
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <h2 className="mb-2 text-xl font-semibold text-white">
            Nenhum cliente cadastrado
          </h2>
          <p className="mb-6 text-sm text-[#8fa3b8]">
            Cadastre seu primeiro cliente para iniciar o monitoramento.
          </p>
          <Button
            className="bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90"
            onClick={() => setViewMode("onboarding")}
          >
            Adicionar Cliente
          </Button>
        </div>
      ) : (
        <ClientList
          clients={clients ?? []}
          onEdit={handleEdit}
          onDelete={handleDelete}
          isLoading={isLoadingList}
        />
      )}

      <DeleteConfirmDialog
        client={deletingClient}
        isOpen={deletingClient !== null}
        onClose={() => setDeletingClient(null)}
        onConfirm={() => deleteMutation.mutate()}
        isDeleting={deleteMutation.isPending}
      />
    </div>
  );
}
