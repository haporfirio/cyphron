import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Plus, ArrowLeft, ShieldPlus, Mail } from "lucide-react";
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
import { InviteDialog } from "@/components/features/clients/InviteDialog";
import { OnboardingWizard } from "@/components/features/clients/OnboardingWizard";
import { Button } from "@/components/ui/button";
import type { ClientListItem } from "@/types";

type ViewMode = "list" | "create" | "edit" | "onboarding";

export function ClientsPage() {
  const queryClient = useQueryClient();
  const[viewMode, setViewMode] = useState<ViewMode>("list");
  const [editingClientId, setEditingClientId] = useState<number | null>(null);
  const [deletingClient, setDeletingClient] = useState<ClientListItem | null>(null);
  const [inviteClient, setInviteClient] = useState<{ id: number; name: string } | null>(null);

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
      queryClient.invalidateQueries({ queryKey:["clients"] });
      setViewMode("list");
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 409) {
        toast.error("Já existe um cliente com este nome.");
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
      toast.success("Alterações salvas com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["clients"] });
      queryClient.invalidateQueries({ queryKey: ["client", editingClientId] });
      setViewMode("list");
      setEditingClientId(null);
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 409) {
        toast.error("Já existe um cliente com este nome.");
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

  // Header reutilizável para voltar à lista
  const BackHeader = ({ title, subtitle }: { title: string; subtitle?: string }) => (
    <div className="mb-6 flex flex-col items-start gap-2">
      <Button
        variant="ghost"
        size="sm"
        onClick={handleCancelForm}
        className="text-text-secondary hover:text-white -ml-2 h-8 px-2"
      >
        <ArrowLeft className="size-4 mr-1.5" />
        Voltar para a lista
      </Button>
      <div>
        <h1 className="font-heading text-2xl font-semibold text-text-primary tracking-tight">
          {title}
        </h1>
        {subtitle && <p className="text-sm text-text-secondary mt-1">{subtitle}</p>}
      </div>
    </div>
  );

  // Onboarding wizard view
  if (viewMode === "onboarding") {
    return (
      <div className="pb-12">
        <BackHeader
          title="Onboarding de Cliente"
          subtitle="Configure a infraestrutura e os domínios para iniciar o monitoramento contínuo."
        />
        <div className="bg-bg-card border border-border rounded-xl p-6 shadow-sm">
          <OnboardingWizard
            onComplete={() => {
              queryClient.invalidateQueries({ queryKey: ["clients"] });
              queryClient.invalidateQueries({ queryKey: ["dashboard"] });
              setViewMode("list");
            }}
            onCancel={handleCancelForm}
          />
        </div>
      </div>
    );
  }

  // Create view
  if (viewMode === "create") {
    return (
      <div className="pb-12">
        <BackHeader title="Adicionar Cliente Manualmente" />
        <div className="mx-auto max-w-2xl bg-bg-card border border-border rounded-xl p-6 shadow-sm">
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
      <div className="pb-12">
        <BackHeader title="Configurações do Cliente" />
        <div className="mx-auto max-w-2xl bg-bg-card border border-border rounded-xl p-6 shadow-sm">
          {isLoadingClient || !editingClient ? (
            <div className="flex flex-col gap-5">
              <div className="h-12 animate-pulse rounded-lg bg-bg-surface border border-border/50" />
              <div className="h-12 animate-pulse rounded-lg bg-bg-surface border border-border/50" />
              <div className="h-24 animate-pulse rounded-lg bg-bg-surface border border-border/50" />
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
    <div className="pb-12">
      <div className="mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-heading text-2xl font-semibold text-text-primary tracking-tight">
            Gerenciamento de Clientes
          </h1>
          <p className="text-sm text-text-secondary mt-1">
            Administre os ambientes monitorados pela plataforma.
          </p>
        </div>
        <Button
          className="bg-accent text-white hover:bg-accent/90 shadow-[0_0_15px_rgba(59,130,246,0.2)] rounded-lg px-4 h-10 gap-2 font-medium"
          onClick={() => setViewMode("onboarding")}
        >
          <Plus className="size-4" />
          Adicionar Cliente
        </Button>
      </div>

      {!isLoadingList && (!clients || clients.length === 0) ? (
        <div className="flex flex-col items-center justify-center py-24 text-center bg-bg-card border border-border border-dashed rounded-xl shadow-sm">
          <div className="w-16 h-16 bg-accent/10 rounded-2xl flex items-center justify-center mb-4 border border-accent/20">
            <ShieldPlus className="size-8 text-accent" />
          </div>
          <h2 className="mb-2 font-heading text-xl font-semibold text-text-primary">
            Nenhum cliente cadastrado
          </h2>
          <p className="mb-6 text-sm text-text-secondary max-w-md">
            Você ainda não possui nenhum ambiente configurado. Adicione seu primeiro cliente para ativar o motor de AIOps e iniciar o monitoramento.
          </p>
          <Button
            className="bg-accent text-white hover:bg-accent/90 shadow-[0_0_15px_rgba(59,130,246,0.2)] gap-2"
            onClick={() => setViewMode("onboarding")}
          >
            <Plus className="size-4" />
            Iniciar Onboarding
          </Button>
        </div>
      ) : (
        <div className="bg-bg-card border border-border rounded-xl shadow-sm overflow-hidden">
          <ClientList
            clients={clients ?? []}
            onEdit={handleEdit}
            onDelete={handleDelete}
            onInvite={(client) => setInviteClient({ id: client.id, name: client.name })}
            isLoading={isLoadingList}
          />
        </div>
      )}

      <DeleteConfirmDialog
        client={deletingClient}
        isOpen={deletingClient !== null}
        onClose={() => setDeletingClient(null)}
        onConfirm={() => deleteMutation.mutate()}
        isDeleting={deleteMutation.isPending}
      />

      <InviteDialog
        clientId={inviteClient?.id ?? 0}
        clientName={inviteClient?.name ?? ""}
        open={!!inviteClient}
        onOpenChange={(open) => !open && setInviteClient(null)}
      />
    </div>
  );
}
