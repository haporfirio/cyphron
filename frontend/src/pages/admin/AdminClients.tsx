import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  getAdminClients,
  activateClient,
  triggerMonthlyAdvisor,
  deleteClient,
} from "@/api/admin";
import { OnboardingWizard } from "@/components/features/clients/OnboardingWizard";
import { SubscriptionBadge } from "@/components/admin/SubscriptionBadge";
import { SendCheckoutButton } from "@/components/admin/SendCheckoutButton";
import { ManualActivateButton } from "@/components/admin/ManualActivateButton";
import { RenewSubscriptionButton } from "@/components/admin/RenewSubscriptionButton";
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
  RefreshCw,
  AlertTriangle,
  Users,
  CheckCircle,
  Clock,
  BrainCircuit,
  Plus,
  Trash2,
} from "lucide-react";
import { format } from "date-fns";
import { toast } from "sonner";
import { useNavigate } from "react-router";

function ExpiryBadge({
  periodEnd,
  source,
}: {
  periodEnd: string | null;
  source: "manual" | "stripe" | null;
}) {
  if (!periodEnd) {
    return <span className="text-xs text-[#475569]">—</span>;
  }
  const end = new Date(periodEnd);
  const now = new Date();
  const msPerDay = 86_400_000;
  const daysLeft = Math.ceil((end.getTime() - now.getTime()) / msPerDay);

  let bg = "bg-[#84FF00]/10";
  let border = "border-[#84FF00]/30";
  let text = "text-[#84FF00]";
  let label = `${daysLeft}d restantes`;

  if (daysLeft <= 0) {
    bg = "bg-[#EF4444]/10";
    border = "border-[#EF4444]/30";
    text = "text-[#EF4444]";
    label = "Vencido";
  } else if (daysLeft <= 3) {
    bg = "bg-[#EF4444]/10";
    border = "border-[#EF4444]/30";
    text = "text-[#EF4444]";
  } else if (daysLeft <= 14) {
    bg = "bg-[#F59E0B]/10";
    border = "border-[#F59E0B]/30";
    text = "text-[#F59E0B]";
  }

  return (
    <div className="flex flex-col gap-0.5">
      <span
        className={`inline-flex items-center gap-1.5 rounded-md border ${border} ${bg} px-2 py-0.5 text-xs font-semibold ${text} w-fit`}
      >
        {label}
      </span>
      <span className="text-[10px] text-[#475569]">
        {format(end, "dd/MM/yyyy")}
        {source === "manual" && " · Pix"}
        {source === "stripe" && " · Stripe"}
      </span>
    </div>
  );
}

function SetupStatusBadge({ status }: { status: string }) {
  // Phase 14 D-12: operator must visually tell pending from active clients.
  if (status === "pending") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md border border-[#F59E0B]/30 bg-[#F59E0B]/10 px-2 py-0.5 text-xs font-semibold text-[#F59E0B]">
        <Clock className="size-3" />
        Pendente
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-[#84FF00]/30 bg-[#84FF00]/10 px-2 py-0.5 text-xs font-semibold text-[#84FF00]">
      <CheckCircle className="size-3" />
      Ativo
    </span>
  );
}

function ActivateClientButton({
  clientId,
  onActivated,
}: {
  clientId: number;
  onActivated: () => void;
}) {
  // Phase 14 D-11/D-12/D-13: inline activate button for pending clients.
  // Disables during in-flight request (mitigates T-14-03-C spam).
  // Shows "ativado com avisos" toast when any scan dispatch failed but never
  // leaks technical detail — reason strings come from the generic backend
  // warning shape (T-14-03-B).
  const [loading, setLoading] = useState(false);

  async function handleClick() {
    setLoading(true);
    try {
      const result = await activateClient(clientId);
      if (result.warnings && result.warnings.length > 0) {
        const scans = result.warnings.map((w) => w.scan).join(", ");
        toast.warning(
          `Ativado com avisos: ${scans} será(ão) reagendado(s).`,
        );
      } else {
        toast.success("Cliente ativado. Scans iniciais em execução.");
      }
      onActivated();
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Falha ao ativar cliente.";
      toast.error(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={loading}
      className="inline-flex items-center gap-1.5 rounded-md border border-[#84FF00]/30 bg-[#84FF00]/10 px-3 py-1.5 text-xs font-semibold text-[#84FF00] transition-colors hover:bg-[#84FF00] hover:text-white disabled:cursor-not-allowed disabled:opacity-60"
    >
      <CheckCircle className="size-3.5" />
      {loading ? "Ativando..." : "Ativar"}
    </button>
  );
}

// LGPD Art. 46: operator dispatches generation but NEVER sees content.
// The advisor is written to AiSummary by the Celery worker and is visible
// only to the authenticated client on /dashboard/resumos-ai.
function TriggerAdvisorButton({ clientId }: { clientId: number }) {
  // Phase 14-02 D-07: inline "Gerar advisor" button for active clients.
  // Disables during in-flight request (mitigates T-14-02-B spam combined
  // with backend slowapi 10/minute limit).
  const [loading, setLoading] = useState(false);

  async function handleClick() {
    setLoading(true);
    try {
      await triggerMonthlyAdvisor(clientId);
      toast.success(
        "Monthly Advisor será gerado em background. O cliente verá o resultado na aba Resumos AI em alguns minutos.",
      );
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Falha ao disparar Monthly Advisor.";
      toast.error(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={loading}
      title="Gerar Monthly Advisor agora"
      className="inline-flex items-center gap-1.5 rounded-md border border-[#0066FF]/30 bg-[#0066FF]/10 px-3 py-1.5 text-xs font-semibold text-[#0066FF] transition-colors hover:bg-[#0066FF] hover:text-white disabled:cursor-not-allowed disabled:opacity-60"
    >
      <BrainCircuit className="size-3.5" />
      {loading ? "Gerando..." : "Advisor"}
    </button>
  );
}

function DeleteClientButton({
  clientId,
  clientName,
  onDeleted,
}: {
  clientId: number;
  clientName: string;
  onDeleted: () => void;
}) {
  const [loading, setLoading] = useState(false);

  async function handleClick() {
    if (!confirm(`Tem certeza que deseja excluir "${clientName}"? Essa ação não pode ser desfeita.`)) {
      return;
    }
    setLoading(true);
    try {
      await deleteClient(clientId);
      toast.success(`"${clientName}" excluído com sucesso.`);
      onDeleted();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Falha ao excluir cliente.";
      toast.error(message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={loading}
      title="Excluir cliente"
      className="inline-flex items-center gap-1.5 rounded-md border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-xs font-semibold text-red-400 transition-colors hover:bg-red-500 hover:text-white disabled:cursor-not-allowed disabled:opacity-60"
    >
      <Trash2 className="size-3.5" />
      {loading ? "Excluindo..." : "Excluir"}
    </button>
  );
}

export function AdminClients() {
  const navigate = useNavigate();
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["admin-clients"],
    queryFn: getAdminClients,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });

  const [showWizard, setShowWizard] = useState(false);

  return (
    <div className="flex flex-col gap-8">
      {/* OnboardingWizard modal overlay */}
      {showWizard && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-start justify-center overflow-y-auto py-8">
          <div className="w-full max-w-3xl">
            <OnboardingWizard
              onComplete={() => {
                setShowWizard(false);
                refetch();
              }}
              onCancel={() => setShowWizard(false)}
            />
          </div>
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold font-heading text-white">
          Clientes
        </h1>
        <div className="flex items-center gap-3">
          <Button
            variant="default"
            size="sm"
            onClick={() => setShowWizard(true)}
            className="bg-[#84FF00] hover:bg-[#6BCC00] text-[#0A1500] font-semibold"
          >
            <Plus className="size-4 mr-2" />
            Novo cliente
          </Button>
          <Button variant="outline" size="sm" onClick={() => refetch()}>
            <RefreshCw className="size-4 mr-2" />
            Atualizar
          </Button>
        </div>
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
          <Users className="mb-4 size-10 text-[#475569]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Nenhum cliente cadastrado
          </h2>
          <p className="text-sm text-[#94A3B8]">
            Convide seu primeiro cliente pelo painel de convites para começar.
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
                  Setup
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Assinatura
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Desde
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Vence em
                </TableHead>
                <TableHead className="text-xs uppercase font-bold text-[#94A3B8]">
                  Ações
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((client) => (
                <TableRow
                  key={client.id}
                  className="border-b border-white/5 hover:bg-[#0f172a]"
                >
                  <TableCell>
                    <button
                      onClick={() => navigate(`/admin/clientes/${client.id}`)}
                      className="text-white font-medium hover:text-[#84FF00] transition-colors text-left"
                    >
                      {client.name}
                    </button>
                  </TableCell>
                  <TableCell className="text-[#94A3B8]">
                    {client.plan_name || "Sem plano"}
                  </TableCell>
                  <TableCell>
                    <SetupStatusBadge status={client.setup_status} />
                  </TableCell>
                  <TableCell>
                    <SubscriptionBadge status={client.subscription_status} />
                  </TableCell>
                  <TableCell className="text-[#94A3B8]">
                    {format(new Date(client.created_at), "dd/MM/yyyy")}
                  </TableCell>
                  <TableCell>
                    <ExpiryBadge
                      periodEnd={client.current_period_end}
                      source={client.subscription_source}
                    />
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2 flex-wrap">
                      {client.setup_status === "pending" && (
                        <ActivateClientButton
                          clientId={client.id}
                          onActivated={() => refetch()}
                        />
                      )}
                      {client.setup_status === "active" && (
                        <TriggerAdvisorButton clientId={client.id} />
                      )}
                      <SendCheckoutButton
                        clientId={client.id}
                        clientEmail={client.email}
                      />
                      {client.subscription_source !== "manual" && (
                        <ManualActivateButton
                          clientId={client.id}
                          clientEmail={client.email}
                          onActivated={() => refetch()}
                        />
                      )}
                      {client.subscription_source === "manual" && (
                        <RenewSubscriptionButton
                          clientId={client.id}
                          clientEmail={client.email}
                          currentPeriodEnd={client.current_period_end}
                          onRenewed={() => refetch()}
                        />
                      )}
                      <DeleteClientButton
                        clientId={client.id}
                        clientName={client.name}
                        onDeleted={() => refetch()}
                      />
                    </div>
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
