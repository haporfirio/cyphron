import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { FileText, Plus, AlertTriangle } from "lucide-react";
import {
  listReports,
  getReport,
  createReport,
  deleteReport,
  getPreviewUrl,
  getPdfUrl,
} from "@/api/reports";
import { CreateReportDialog } from "@/components/features/reports/CreateReportDialog";
import { ReportList } from "@/components/features/reports/ReportList";
import { ReportEditor } from "@/components/features/reports/ReportEditor";
import { DeleteReportDialog } from "@/components/features/reports/DeleteReportDialog";
import { PreviewDialog } from "@/components/features/reports/PreviewDialog";
import { Button } from "@/components/ui/button";
import type { ReportListItem } from "@/types";

/**
 * Phase 14-03 (D-14/D-15): admin page that mounts the 4 orphan report
 * components (CreateReportDialog, ReportList, ReportEditor, DeleteReportDialog,
 * plus PreviewDialog used by the editor) under /admin/relatorios.
 *
 * The v1/v2 ReportsPage was deleted during Phase 13-04 cleanup; this page
 * restores operator access to the already-working POST /api/reports/ backend.
 * Note: the orphan components were built for v1/v2 with a controlled prop
 * surface — this page is the orchestrator that owns all dialog state and
 * query/mutation wiring.
 */
export function AdminReports() {
  const queryClient = useQueryClient();

  // Dialog state
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [editingReportId, setEditingReportId] = useState<number | null>(null);
  const [reportToDelete, setReportToDelete] = useState<ReportListItem | null>(
    null,
  );
  const [previewReportId, setPreviewReportId] = useState<number | null>(null);

  // List query
  const {
    data: reports,
    isLoading: isLoadingList,
    isError: isListError,
    refetch: refetchList,
  } = useQuery({
    queryKey: ["reports"],
    queryFn: () => listReports(),
    staleTime: 30 * 1000,
  });

  // Single report query (driven by editor state)
  const { data: editingReport, isLoading: isLoadingEditor } = useQuery({
    queryKey: ["report", editingReportId],
    queryFn: () => getReport(editingReportId as number),
    enabled: editingReportId !== null,
  });

  // Create mutation
  const createMutation = useMutation({
    mutationFn: ({
      clientId,
      aiPrefill,
    }: {
      clientId: number;
      aiPrefill: boolean;
    }) => createReport({ client_id: clientId, ai_prefill: aiPrefill }),
    onSuccess: (report) => {
      toast.success("Rascunho de relatório criado.");
      setIsCreateOpen(false);
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      // Jump straight into the editor for the new report.
      setEditingReportId(report.id);
    },
    onError: () => {
      toast.error("Erro ao criar rascunho de relatório.");
    },
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: number) => deleteReport(id),
    onSuccess: () => {
      toast.success("Relatório excluído.");
      setReportToDelete(null);
      queryClient.invalidateQueries({ queryKey: ["reports"] });
    },
    onError: () => {
      toast.error("Erro ao excluir relatório.");
    },
  });

  // Preview + PDF handlers (fetch blob to preserve cookies)
  function handlePreview(id: number) {
    setPreviewReportId(id);
  }

  async function handleDownloadPdf(id: number) {
    try {
      const res = await fetch(getPdfUrl(id), { credentials: "include" });
      if (!res.ok) throw new Error("Falha ao gerar PDF");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const disposition = res.headers.get("Content-Disposition");
      a.download =
        disposition?.match(/filename="(.+)"/)?.[1] ?? "relatorio.pdf";
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("Erro ao baixar PDF.");
    }
  }

  // When editing a specific report, render the editor full-width.
  if (editingReportId !== null) {
    if (isLoadingEditor || !editingReport) {
      return (
        <div className="flex items-center justify-center py-24 text-[#94A3B8]">
          Carregando relatório...
        </div>
      );
    }
    return (
      <ReportEditor
        report={editingReport}
        onBack={() => {
          setEditingReportId(null);
          refetchList();
        }}
      />
    );
  }

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <FileText className="size-6 text-[#84FF00]" />
          <h1 className="text-2xl font-bold font-heading text-white">
            Relatórios
          </h1>
        </div>
        <Button
          onClick={() => setIsCreateOpen(true)}
          className="bg-[#84FF00] text-white hover:bg-[#84FF00]/90"
        >
          <Plus className="mr-1.5 size-4" />
          Novo Relatório
        </Button>
      </div>

      {/* Error state */}
      {isListError && (
        <div className="flex flex-col items-center justify-center py-24 text-center bg-[#0D1117] rounded-xl border border-white/5">
          <AlertTriangle className="mb-4 size-10 text-[#F59E0B]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Erro ao carregar relatórios
          </h2>
          <p className="text-sm text-[#94A3B8] mb-4">
            Não foi possível carregar a lista. Tente novamente em instantes.
          </p>
          <Button variant="outline" onClick={() => refetchList()}>
            Tentar novamente
          </Button>
        </div>
      )}

      {/* Empty state */}
      {!isListError && reports && reports.length === 0 && !isLoadingList && (
        <div className="flex flex-col items-center justify-center py-24 text-center bg-[#0D1117] rounded-xl border border-white/5">
          <FileText className="mb-4 size-10 text-[#475569]" />
          <h2 className="mb-2 text-xl font-semibold text-white">
            Nenhum relatório gerado
          </h2>
          <p className="text-sm text-[#94A3B8] mb-4">
            Clique em "Novo Relatório" para gerar o primeiro rascunho a partir
            dos dados de monitoramento de um cliente.
          </p>
        </div>
      )}

      {/* List */}
      {!isListError && (reports?.length ?? 0) > 0 && (
        <div className="bg-[#0D1117] border border-white/5 rounded-xl p-5">
          <ReportList
            reports={reports ?? []}
            isLoading={isLoadingList}
            onEdit={(id) => setEditingReportId(id)}
            onDelete={(report) => setReportToDelete(report)}
            onPreview={handlePreview}
            onDownloadPdf={handleDownloadPdf}
          />
        </div>
      )}

      {/* Loading placeholder while first list fetch runs */}
      {isLoadingList && !reports && (
        <div className="bg-[#0D1117] border border-white/5 rounded-xl p-5 text-[#94A3B8]">
          Carregando relatórios...
        </div>
      )}

      {/* Create dialog */}
      <CreateReportDialog
        isOpen={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        onSubmit={(clientId, aiPrefill) =>
          createMutation.mutate({ clientId, aiPrefill })
        }
        isCreating={createMutation.isPending}
      />

      {/* Delete dialog */}
      <DeleteReportDialog
        report={reportToDelete}
        isOpen={reportToDelete !== null}
        onClose={() => setReportToDelete(null)}
        onConfirm={() => {
          if (reportToDelete) deleteMutation.mutate(reportToDelete.id);
        }}
        isDeleting={deleteMutation.isPending}
      />

      {/* Preview dialog */}
      <PreviewDialog
        isOpen={previewReportId !== null}
        onClose={() => setPreviewReportId(null)}
        previewUrl={
          previewReportId !== null ? getPreviewUrl(previewReportId) : ""
        }
        onDownloadPdf={() => {
          if (previewReportId !== null) handleDownloadPdf(previewReportId);
        }}
      />
    </div>
  );
}
