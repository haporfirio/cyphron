import { useState, useEffect, useRef } from "react";
import { useParams, Link } from "react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ArrowLeft } from "lucide-react";
import { getAlert, updateAlert } from "@/api/alerts";
import { SeverityBadge } from "@/components/features/alerts/SeverityBadge";
import { AlertTimeline } from "@/components/features/alerts/AlertTimeline";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";

const statusLabelMap: Record<string, string> = {
  unread: "Nao lido",
  read: "Lido",
  resolved: "Resolvido",
};

export function AlertDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const alertId = Number(id);
  const markedReadRef = useRef(false);

  const [operatorNotes, setOperatorNotes] = useState("");
  const [rawDataOpen, setRawDataOpen] = useState(false);

  const { data: alert, isLoading, isError } = useQuery({
    queryKey: ["alert", alertId],
    queryFn: () => getAlert(alertId),
    enabled: !isNaN(alertId),
  });

  // Initialize operator notes from alert data
  useEffect(() => {
    if (alert?.operator_notes) {
      setOperatorNotes(alert.operator_notes);
    }
  }, [alert?.operator_notes]);

  // Auto-mark as read
  const markReadMutation = useMutation({
    mutationFn: () => updateAlert(alertId, { status: "read" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alert", alertId] });
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alertSummary"] });
    },
    onError: () => {
      toast.error("Erro ao marcar alerta como lido.");
    },
  });

  useEffect(() => {
    if (alert && alert.status === "unread" && !markedReadRef.current) {
      markedReadRef.current = true;
      markReadMutation.mutate();
    }
  }, [alert]); // eslint-disable-line react-hooks/exhaustive-deps

  // Resolve mutation
  const resolveMutation = useMutation({
    mutationFn: () => updateAlert(alertId, { status: "resolved" }),
    onSuccess: () => {
      toast.success("Alerta marcado como resolvido.");
      queryClient.invalidateQueries({ queryKey: ["alert", alertId] });
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alertSummary"] });
    },
    onError: () => {
      toast.error("Erro ao resolver alerta. Tente novamente.");
    },
  });

  // Save notes mutation
  const saveNotesMutation = useMutation({
    mutationFn: () =>
      updateAlert(alertId, { operator_notes: operatorNotes }),
    onSuccess: () => {
      toast.success("Notas salvas com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["alert", alertId] });
    },
    onError: () => {
      toast.error("Erro ao salvar notas. Tente novamente.");
    },
  });

  if (isLoading) {
    return (
      <div className="flex flex-col gap-6">
        <Skeleton className="h-6 w-48 bg-[#1e293b]" />
        <Skeleton className="h-8 w-24 bg-[#1e293b]" />
        <Skeleton className="h-6 w-96 bg-[#1e293b]" />
        <Skeleton className="h-32 w-full bg-[#1e293b]" />
        <Skeleton className="h-48 w-full bg-[#1e293b]" />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="py-24 text-center">
        <p className="mb-2 text-[#e2e8f0]">Erro ao carregar alerta.</p>
        <p className="mb-4 text-sm text-[#94a3b8]">Verifique sua conexao e tente novamente.</p>
        <Link to="/alertas" className="text-[#0066FF] hover:underline">
          Voltar para Alertas
        </Link>
      </div>
    );
  }

  if (!alert) {
    return (
      <div className="py-24 text-center">
        <p className="text-[#94a3b8]">Alerta nao encontrado.</p>
        <Link to="/alertas" className="text-[#0066FF] hover:underline">
          Voltar para Alertas
        </Link>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Back link */}
      <Link
        to="/alertas"
        className="inline-flex items-center gap-2 text-sm text-[#94a3b8] hover:text-[#e2e8f0]"
      >
        <ArrowLeft className="size-4" />
        Voltar para Alertas
      </Link>

      {/* Severity + Status badges */}
      <div className="flex items-center gap-3">
        <SeverityBadge severity={alert.severity} size="lg" />
        <Badge variant="secondary">
          {statusLabelMap[alert.status] ?? alert.status}
        </Badge>
      </div>

      {/* Title */}
      <h1 className="text-xl font-semibold text-[#e2e8f0]">{alert.title}</h1>

      {/* Descricao */}
      <section>
        <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#94a3b8]">
          Descricao
        </h2>
        <p className="text-sm text-[#e2e8f0]">{alert.description}</p>
      </section>

      {/* Dados Tecnicos */}
      {alert.technical_data && (
        <section>
          <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#94a3b8]">
            Dados Tecnicos
          </h2>
          <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
            <dl className="flex flex-col gap-2 font-mono text-sm">
              {Object.entries(alert.technical_data).map(([key, value]) => (
                <div key={key} className="flex gap-3">
                  <dt className="shrink-0 text-[#94a3b8]">{key}:</dt>
                  <dd className="text-[#e2e8f0]">{String(value)}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>
      )}

      {/* Acao Recomendada */}
      {alert.recommended_action && (
        <section>
          <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#94a3b8]">
            Acao Recomendada
          </h2>
          <p className="text-sm text-[#e2e8f0]">
            {alert.recommended_action}
          </p>
        </section>
      )}

      {/* Historico */}
      <section>
        <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#94a3b8]">
          Historico
        </h2>
        <AlertTimeline alert={alert} />
      </section>

      {/* Notas do Operador */}
      <section>
        <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#94a3b8]">
          Notas do Operador
        </h2>
        <textarea
          className="min-h-[120px] w-full rounded-lg border border-[#334155] bg-[#1e293b] p-4 text-sm text-[#e2e8f0] placeholder:text-[#94a3b8] focus:border-[#0066FF] focus:outline-none focus:ring-2 focus:ring-[#0066FF]/50"
          placeholder="Adicione notas sobre as acoes tomadas..."
          value={operatorNotes}
          onChange={(e) => setOperatorNotes(e.target.value)}
        />
        <Button
          variant="secondary"
          size="sm"
          className="mt-2"
          onClick={() => saveNotesMutation.mutate()}
          disabled={saveNotesMutation.isPending}
        >
          {saveNotesMutation.isPending ? "Salvando..." : "Salvar Notas"}
        </Button>
      </section>

      {/* Dados Brutos */}
      {alert.technical_data && (
        <Collapsible open={rawDataOpen} onOpenChange={setRawDataOpen}>
          <CollapsibleTrigger className="flex items-center gap-2 text-xs uppercase tracking-[0.05em] text-[#94a3b8] hover:text-[#e2e8f0]">
            Dados Brutos
            <span className="text-xs">
              {rawDataOpen ? "[-]" : "[+]"}
            </span>
          </CollapsibleTrigger>
          <CollapsibleContent>
            <pre className="mt-2 overflow-x-auto rounded-lg border border-[#334155] bg-[#1e293b] p-4 font-mono text-sm text-[#e2e8f0]">
              {JSON.stringify(alert.technical_data, null, 2)}
            </pre>
          </CollapsibleContent>
        </Collapsible>
      )}

      {/* Resolve button */}
      {alert.status !== "resolved" && (
        <div className="border-t border-[#334155] pt-6">
          <Button
            className="bg-[#0066FF] text-white hover:bg-[#0066FF]/90"
            onClick={() => resolveMutation.mutate()}
            disabled={resolveMutation.isPending}
          >
            {resolveMutation.isPending
              ? "Resolvendo..."
              : "Marcar como Resolvido"}
          </Button>
        </div>
      )}
    </div>
  );
}
