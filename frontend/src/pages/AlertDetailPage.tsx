import { useState, useEffect, useRef } from "react";
import { useParams, Link } from "react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ArrowLeft } from "lucide-react";
import { getAlert, updateAlert } from "@/api/alerts";
import { SeverityBadge } from "@/components/features/alerts/SeverityBadge";
import { AlertTimeline } from "@/components/features/alerts/AlertTimeline";
import { AiSummaryInline } from "@/components/features/alerts/AiSummaryInline";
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
        <Skeleton className="h-6 w-48 bg-[#0c1228]" />
        <Skeleton className="h-8 w-24 bg-[#0c1228]" />
        <Skeleton className="h-6 w-96 bg-[#0c1228]" />
        <Skeleton className="h-32 w-full bg-[#0c1228]" />
        <Skeleton className="h-48 w-full bg-[#0c1228]" />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="py-24 text-center">
        <p className="mb-2 text-white">Erro ao carregar alerta.</p>
        <p className="mb-4 text-sm text-[#8fa3b8]">Verifique sua conexao e tente novamente.</p>
        <Link to="/alertas" className="text-[#4d70ff] hover:underline">
          Voltar para Alertas
        </Link>
      </div>
    );
  }

  if (!alert) {
    return (
      <div className="py-24 text-center">
        <p className="text-[#8fa3b8]">Alerta nao encontrado.</p>
        <Link to="/alertas" className="text-[#4d70ff] hover:underline">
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
        className="inline-flex items-center gap-2 text-sm text-[#8fa3b8] hover:text-white"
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
      <h1 className="text-xl font-semibold text-white">{alert.title}</h1>

      {/* Descricao */}
      <section>
        <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
          Descricao
        </h2>
        <p className="text-sm text-white">{alert.description}</p>
      </section>

      {/* AI Summary -- for log-type and CVE alerts */}
      <AiSummaryInline
        alertId={alert.id}
        alertType={alert.alert_type}
        existingSummary={
          (alert as Record<string, unknown>).ai_summary as
            | { content: string; model_used: string; generated_at: string }
            | null
            | undefined
        }
      />

      {/* CVE-specific: NVD link + tech details */}
      {(alert.alert_type === "cve_critical" || alert.alert_type === "cve_high") &&
        alert.technical_data && (
          <section className="flex flex-wrap items-center gap-2">
            {(alert.technical_data as Record<string, unknown>).technology && (
              <Badge variant="secondary">
                {String((alert.technical_data as Record<string, unknown>).technology)}
                {(alert.technical_data as Record<string, unknown>).version &&
                  ` ${String((alert.technical_data as Record<string, unknown>).version)}`}
              </Badge>
            )}
            {(alert.technical_data as Record<string, unknown>).cvss_score && (
              <Badge className="border-transparent bg-[#f5a31a] text-white">
                CVSS {String((alert.technical_data as Record<string, unknown>).cvss_score)}
              </Badge>
            )}
            {(alert.technical_data as Record<string, unknown>).cve_id && (
              <a
                href={`https://nvd.nist.gov/vuln/detail/${String((alert.technical_data as Record<string, unknown>).cve_id)}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-sm text-[#4d70ff] hover:underline"
              >
                Ver no NVD
                <svg className="size-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6M15 3h6v6M10 14L21 3" />
                </svg>
              </a>
            )}
          </section>
        )}

      {/* Dados Tecnicos */}
      {alert.technical_data && (
        <section>
          <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
            Dados Tecnicos
          </h2>
          <div className="rounded-lg border border-[rgba(140,160,220,0.07)] bg-[#0c1228] p-4">
            <dl className="flex flex-col gap-2 font-mono text-sm">
              {Object.entries(alert.technical_data).map(([key, value]) => (
                <div key={key} className="flex gap-3">
                  <dt className="shrink-0 text-[#8fa3b8]">{key}:</dt>
                  <dd className="text-white">{String(value)}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>
      )}

      {/* Acao Recomendada */}
      {alert.recommended_action && (
        <section>
          <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
            Acao Recomendada
          </h2>
          <p className="text-sm text-white">
            {alert.recommended_action}
          </p>
        </section>
      )}

      {/* Historico */}
      <section>
        <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
          Historico
        </h2>
        <AlertTimeline alert={alert} />
      </section>

      {/* Notas do Operador */}
      <section>
        <h2 className="mb-2 text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
          Notas do Operador
        </h2>
        <textarea
          className="min-h-[120px] w-full rounded-lg border border-[rgba(140,160,220,0.07)] bg-[#0c1228] p-4 text-sm text-white placeholder:text-[#8fa3b8] focus:border-[#4d70ff] focus:outline-none focus:ring-2 focus:ring-[#4d70ff]/50"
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
          <CollapsibleTrigger className="flex items-center gap-2 text-xs uppercase tracking-[0.05em] text-[#8fa3b8] hover:text-white">
            Dados Brutos
            <span className="text-xs">
              {rawDataOpen ? "[-]" : "[+]"}
            </span>
          </CollapsibleTrigger>
          <CollapsibleContent>
            <pre className="mt-2 overflow-x-auto rounded-lg border border-[rgba(140,160,220,0.07)] bg-[#0c1228] p-4 font-mono text-sm text-white">
              {JSON.stringify(alert.technical_data, null, 2)}
            </pre>
          </CollapsibleContent>
        </Collapsible>
      )}

      {/* Resolve button */}
      {alert.status !== "resolved" && (
        <div className="border-t border-[rgba(140,160,220,0.07)] pt-6">
          <Button
            className="bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90"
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
