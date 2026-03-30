import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  Plus,
  FileText,
  FileClock,
  FileCheck2,
  ShieldCheck,
  Filter,
} from "lucide-react";
import {
  listReports,
  getReport,
  createReport,
  deleteReport,
  getPreviewUrl,
  getPdfUrl,
} from "@/api/reports";
import { ApiError } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { listClients } from "@/api/clients";
import { ReportList } from "@/components/features/reports/ReportList";
import { ReportEditor } from "@/components/features/reports/ReportEditor";
import { CreateReportDialog } from "@/components/features/reports/CreateReportDialog";
import { DeleteReportDialog } from "@/components/features/reports/DeleteReportDialog";
import { PreviewDialog } from "@/components/features/reports/PreviewDialog";
import type { ReportListItem } from "@/types";

type ViewMode = "list" | "edit";

export function ReportsPage() {
  const queryClient = useQueryClient();
  const [viewMode, setViewMode] = useState<ViewMode>("list");
  const [editingReportId, setEditingReportId] = useState<number | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [deletingReport, setDeletingReport] = useState<ReportListItem | null>(
    null,
  );
  const [previewingId, setPreviewingId] = useState<number | null>(null);
  const [clientFilter, setClientFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const { data: reports, isLoading: isLoadingReports } = useQuery({
    queryKey: [
      "reports",
      clientFilter === "all" ? undefined : Number(clientFilter),
      statusFilter === "all" ? undefined : statusFilter,
    ],
    queryFn: () =>
      listReports(
        clientFilter === "all" ? undefined : Number(clientFilter),
        statusFilter === "all" ? undefined : statusFilter,
      ),
  });

  const { data: clients } = useQuery({
    queryKey: ["clients"],
    queryFn: listClients,
  });

  const { data: editingReport, isLoading: isLoadingReport } = useQuery({
    queryKey: ["report", editingReportId],
    queryFn: () => getReport(editingReportId!),
    enabled: editingReportId !== null && viewMode === "edit",
  });

  const createMutation = useMutation({
    mutationFn: (data: { clientId: number; aiPrefill: boolean }) =>
      createReport({ client_id: data.clientId, ai_prefill: data.aiPrefill }),
    onSuccess: (report) => {
      toast.success("Relatório criado com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      setShowCreate(false);
      setEditingReportId(report.id);
      setViewMode("edit");
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 404) {
        toast.error("Cliente não encontrado.");
      } else {
        toast.error("Erro ao criar relatório.");
      }
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteReport(deletingReport!.id),
    onSuccess: () => {
      toast.success("Relatório excluído com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      setDeletingReport(null);
    },
    onError: () => {
      toast.error("Erro ao excluir relatório.");
    },
  });

  function handleEdit(id: number) {
    setEditingReportId(id);
    setViewMode("edit");
  }

  function handleBackToList() {
    setViewMode("list");
    setEditingReportId(null);
  }

  async function handleDownloadPdf(id: number) {
    try {
      const res = await fetch(getPdfUrl(id), { credentials: "include" });
      if (!res.ok) throw new Error("Falha ao gerar PDF");
      const blob = await res.blob();
      const blobUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      const disposition = res.headers.get("Content-Disposition");
      a.download =
        disposition?.match(/filename="(.+)"/)?.[1] ?? "relatorio.pdf";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(blobUrl);
    } catch {
      console.error("Erro ao baixar PDF");
    }
  }

  // Stats
  const totalReports = reports?.length ?? 0;
  const draftCount =
    reports?.filter((r) => r.status === "draft").length ?? 0;
  const publishedCount =
    reports?.filter((r) => r.status === "published").length ?? 0;
  const scoredReports =
    reports?.filter((r) => r.security_score !== null) ?? [];
  const avgScore =
    scoredReports.length > 0
      ? Math.round(
          scoredReports.reduce(
            (acc, r) => acc + (r.security_score ?? 0),
            0,
          ) / scoredReports.length,
        )
      : null;

  // Edit view
  if (viewMode === "edit") {
    if (isLoadingReport || !editingReport) {
      return (
        <div>
          <div className="mb-8">
            <div className="mb-3 h-4 w-32 animate-pulse rounded bg-bg-card" />
            <div className="h-6 w-48 animate-pulse rounded bg-bg-card" />
          </div>
          <div className="flex flex-col gap-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className="h-16 animate-pulse rounded-xl bg-bg-card border border-border"
              />
            ))}
          </div>
        </div>
      );
    }

    return <ReportEditor report={editingReport} onBack={handleBackToList} />;
  }

  // List view
  return (
    <div className="flex flex-col gap-8 pb-12">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="font-heading text-2xl font-semibold text-text-primary tracking-tight">
          Relatórios
        </h1>
        <Button
          className="bg-accent text-white hover:bg-accent/90 gap-2"
          onClick={() => setShowCreate(true)}
        >
          <Plus className="size-4" />
          Novo Relatório
        </Button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border">
          <div className="flex items-center gap-2 mb-3">
            <FileText className="size-4 text-text-secondary" />
            <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
              Total
            </span>
          </div>
          <span className="font-heading text-3xl font-bold text-text-primary">
            {totalReports}
          </span>
        </div>

        <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border">
          <div className="flex items-center gap-2 mb-3">
            <FileClock className="size-4 text-status-warn" />
            <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
              Rascunhos
            </span>
          </div>
          <span
            className={`font-heading text-3xl font-bold ${draftCount > 0 ? "text-status-warn" : "text-text-primary"}`}
          >
            {draftCount}
          </span>
        </div>

        <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border">
          <div className="flex items-center gap-2 mb-3">
            <FileCheck2 className="size-4 text-status-ok" />
            <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
              Publicados
            </span>
          </div>
          <span className="font-heading text-3xl font-bold text-status-ok">
            {publishedCount}
          </span>
        </div>

        <div className="flex flex-col p-5 bg-bg-card rounded-xl border border-border">
          <div className="flex items-center gap-2 mb-3">
            <ShieldCheck className="size-4 text-accent" />
            <span className="text-xs font-semibold text-text-secondary uppercase tracking-wider">
              Score Médio
            </span>
          </div>
          <span className="font-heading text-3xl font-bold text-accent">
            {avgScore !== null ? avgScore : "\u2014"}
          </span>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-4 bg-bg-card border border-border rounded-xl p-3">
        <div className="flex items-center gap-2 text-text-muted px-2">
          <Filter className="size-4" />
          <span className="text-xs uppercase font-bold tracking-widest">
            Filtros
          </span>
        </div>

        <div className="h-6 w-px bg-border hidden sm:block" />

        <div className="flex items-center gap-2">
          <span className="text-[10px] uppercase font-bold tracking-wider text-text-secondary">
            Cliente:
          </span>
          <Select value={clientFilter} onValueChange={setClientFilter}>
            <SelectTrigger className="h-8 w-44 border-border bg-bg-surface text-text-primary text-sm">
              <SelectValue placeholder="Todos" />
            </SelectTrigger>
            <SelectContent className="border-border bg-bg-surface">
              <SelectItem value="all" className="hover:bg-bg-hover">
                Todos os clientes
              </SelectItem>
              {clients?.map((client) => (
                <SelectItem
                  key={client.id}
                  value={String(client.id)}
                  className="hover:bg-bg-hover"
                >
                  {client.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-[10px] uppercase font-bold tracking-wider text-text-secondary">
            Status:
          </span>
          <div className="flex items-center bg-bg-surface border border-border rounded-lg p-0.5">
            {[
              { value: "all", label: "Todos" },
              { value: "draft", label: "Rascunhos" },
              { value: "published", label: "Publicados" },
            ].map((opt) => (
              <Button
                key={opt.value}
                variant={statusFilter === opt.value ? "default" : "ghost"}
                size="sm"
                onClick={() => setStatusFilter(opt.value)}
                className={`h-7 px-3 text-xs ${
                  statusFilter === opt.value
                    ? "bg-accent text-white"
                    : "text-text-secondary"
                }`}
              >
                {opt.label}
              </Button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      {!isLoadingReports && (!reports || reports.length === 0) ? (
        <div className="flex flex-col items-center justify-center py-20 text-center bg-bg-card rounded-xl border border-border">
          <div className="mb-5 flex size-16 items-center justify-center rounded-xl bg-bg-surface border border-border">
            <FileText className="size-7 text-text-muted" />
          </div>
          <h2 className="mb-2 font-heading text-xl font-semibold text-text-primary">
            Nenhum relatório encontrado
          </h2>
          <p className="mb-6 max-w-md text-sm text-text-secondary leading-relaxed">
            Crie relatórios mensais de segurança para seus clientes. Cada
            relatório consolida 30 dias de monitoramento em um PDF profissional
            pronto para entrega.
          </p>
          <Button
            className="bg-accent text-white hover:bg-accent/90 gap-2"
            onClick={() => setShowCreate(true)}
          >
            <Plus className="size-4" />
            Criar Primeiro Relatório
          </Button>
        </div>
      ) : (
        <ReportList
          reports={reports ?? []}
          isLoading={isLoadingReports}
          onEdit={handleEdit}
          onDelete={setDeletingReport}
          onPreview={setPreviewingId}
          onDownloadPdf={handleDownloadPdf}
        />
      )}

      <CreateReportDialog
        isOpen={showCreate}
        onClose={() => setShowCreate(false)}
        onSubmit={(clientId, aiPrefill) =>
          createMutation.mutate({ clientId, aiPrefill })
        }
        isCreating={createMutation.isPending}
      />

      <DeleteReportDialog
        report={deletingReport}
        isOpen={deletingReport !== null}
        onClose={() => setDeletingReport(null)}
        onConfirm={() => deleteMutation.mutate()}
        isDeleting={deleteMutation.isPending}
      />

      {previewingId !== null && (
        <PreviewDialog
          isOpen
          onClose={() => setPreviewingId(null)}
          previewUrl={getPreviewUrl(previewingId)}
          onDownloadPdf={() => handleDownloadPdf(previewingId)}
        />
      )}
    </div>
  );
}
