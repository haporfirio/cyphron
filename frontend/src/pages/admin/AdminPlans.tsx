import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { getAdminPlans, deactivatePlan } from "@/api/admin";
import { PlanDialog } from "@/components/admin/PlanDialog";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  RefreshCw,
  AlertTriangle,
  Plus,
  CreditCard,
  Loader2,
} from "lucide-react";
import type { PlanData } from "@/types";

export function AdminPlans() {
  const queryClient = useQueryClient();

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["admin-plans"],
    queryFn: getAdminPlans,
    staleTime: 5 * 60 * 1000,
  });

  // PlanDialog state
  const [planDialogOpen, setPlanDialogOpen] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState<PlanData | null>(null);

  // Deactivate dialog state
  const [deactivateDialogOpen, setDeactivateDialogOpen] = useState(false);
  const [planToDeactivate, setPlanToDeactivate] = useState<PlanData | null>(
    null,
  );

  const deactivateMutation = useMutation({
    mutationFn: (planId: number) => deactivatePlan(planId),
    onSuccess: () => {
      toast.success("Plano desativado com sucesso.");
      setDeactivateDialogOpen(false);
      setPlanToDeactivate(null);
      queryClient.invalidateQueries({ queryKey: ["admin-plans"] });
    },
    onError: () => {
      toast.error("Erro ao desativar o plano. Tente novamente.");
    },
  });

  const handleCreateClick = () => {
    setSelectedPlan(null);
    setPlanDialogOpen(true);
  };

  const handleEditClick = (plan: PlanData) => {
    setSelectedPlan(plan);
    setPlanDialogOpen(true);
  };

  const handleDeactivateClick = (plan: PlanData) => {
    setPlanToDeactivate(plan);
    setDeactivateDialogOpen(true);
  };

  const handlePlanSuccess = () => {
    queryClient.invalidateQueries({ queryKey: ["admin-plans"] });
  };

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold font-heading text-white">
          Gestão de Planos
        </h1>
        <div className="flex items-center gap-3">
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            <RefreshCw className="size-4 mr-2" />
            Atualizar
          </Button>
          <Button
            size="sm"
            className="bg-[#84FF00] hover:bg-[#84FF00]/90 text-white"
            onClick={handleCreateClick}
          >
            <Plus className="size-4 mr-2" />
            Criar Plano
          </Button>
        </div>
      </div>

      {/* Loading */}
      {isLoading && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-48 rounded-xl bg-[#0D1117]" />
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

      {/* Empty state */}
      {data && data.length === 0 && (
        <div className="flex flex-col items-center justify-center py-24 text-center bg-[#0D1117] rounded-xl border border-white/5">
          <CreditCard className="mb-4 size-10 text-[#475569]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Nenhum plano configurado
          </h2>
          <p className="text-sm text-[#94A3B8]">
            Crie seu primeiro plano para definir os limites e preços do serviço.
          </p>
        </div>
      )}

      {/* Plan cards grid */}
      {data && data.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
          {data.map((plan) => (
            <div
              key={plan.id}
              className="bg-[#0D1117] border border-white/5 hover:border-[#84FF00]/20 p-6 rounded-xl transition-colors"
            >
              {/* Title */}
              <h3 className="text-[20px] font-bold font-heading text-white mb-2">
                {plan.name}
              </h3>

              {/* Price */}
              <p className="text-[24px] font-bold font-heading text-[#F8FAFC]">
                R${" "}
                {(plan.monthly_price_cents / 100).toLocaleString("pt-BR", {
                  minimumFractionDigits: 2,
                })}
                /mês
              </p>

              {/* Setup fee */}
              <p className="text-sm text-[#94A3B8] mt-1">
                Setup: R${" "}
                {(plan.setup_fee_cents / 100).toLocaleString("pt-BR", {
                  minimumFractionDigits: 2,
                })}
              </p>

              <Separator className="my-4" />

              {/* Limits */}
              <div className="mb-4">
                <p className="text-sm font-bold text-white mb-2">Limites:</p>
                <ul className="space-y-1">
                  <li className="text-sm text-[#94A3B8] flex items-center gap-2">
                    <span className="inline-block size-1 rounded-full bg-[#94A3B8]" />
                    {plan.max_domains} domínios
                  </li>
                  <li className="text-sm text-[#94A3B8] flex items-center gap-2">
                    <span className="inline-block size-1 rounded-full bg-[#94A3B8]" />
                    {plan.max_endpoints} endpoints
                  </li>
                  <li className="text-sm text-[#94A3B8] flex items-center gap-2">
                    <span className="inline-block size-1 rounded-full bg-[#94A3B8]" />
                    Intervalo: {plan.monitor_interval_minutes} min
                  </li>
                </ul>
              </div>

              {/* Status badge */}
              <div className="mb-4">
                {plan.is_active ? (
                  <Badge
                    variant="outline"
                    className="border-transparent"
                    style={{
                      color: "#10B981",
                      backgroundColor: "rgba(16,185,129,0.1)",
                    }}
                  >
                    Ativo
                  </Badge>
                ) : (
                  <Badge
                    variant="outline"
                    className="border-transparent"
                    style={{
                      color: "#EF4444",
                      backgroundColor: "rgba(239,68,68,0.1)",
                    }}
                  >
                    Inativo
                  </Badge>
                )}
              </div>

              {/* Action buttons */}
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleEditClick(plan)}
                >
                  Editar
                </Button>
                {plan.is_active && (
                  <Button
                    variant="outline"
                    size="sm"
                    className="text-red-400 border-red-400/30 hover:bg-red-400/10"
                    onClick={() => handleDeactivateClick(plan)}
                  >
                    Desativar
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* PlanDialog for create/edit */}
      <PlanDialog
        open={planDialogOpen}
        onOpenChange={setPlanDialogOpen}
        plan={selectedPlan}
        onSuccess={handlePlanSuccess}
      />

      {/* Deactivate confirmation dialog */}
      <Dialog open={deactivateDialogOpen} onOpenChange={setDeactivateDialogOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Desativar Plano</DialogTitle>
            <DialogDescription>
              Tem certeza que deseja desativar o plano &apos;
              {planToDeactivate?.name}&apos;? Clientes existentes não serão
              afetados, mas novos clientes não poderão selecionar este plano.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter className="gap-2 sm:gap-0">
            <Button
              variant="ghost"
              onClick={() => setDeactivateDialogOpen(false)}
              disabled={deactivateMutation.isPending}
            >
              Cancelar
            </Button>
            <Button
              variant="destructive"
              onClick={() =>
                planToDeactivate &&
                deactivateMutation.mutate(planToDeactivate.id)
              }
              disabled={deactivateMutation.isPending}
            >
              {deactivateMutation.isPending && (
                <Loader2 className="size-4 mr-2 animate-spin" />
              )}
              Desativar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
