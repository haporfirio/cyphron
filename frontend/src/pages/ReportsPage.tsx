import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { FileText, Plus } from "lucide-react";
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

  // Fetch reports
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

  // Fetch clients for filter dropdown
  const { data: clients } = useQuery({
    queryKey: ["clients"],
    queryFn: listClients,
  });

  // Fetch single report for editing
  const { data: editingReport, isLoading: isLoadingReport } = useQuery({
    queryKey: ["report", editingReportId],
    queryFn: () => getReport(editingReportId!),
    enabled: editingReportId !== null && viewMode === "edit",
  });

  // Create mutation
  const createMutation = useMutation({
    mutationFn: (data: { clientId: number; aiPrefill: boolean }) =>
      createReport({ client_id: data.clientId, ai_prefill: data.aiPrefill }),
    onSuccess: (report) => {
      toast.success("Relatorio criado com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      setShowCreate(false);
      setEditingReportId(report.id);
      setViewMode("edit");
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 404) {
        toast.error("Cliente nao encontrado.");
      } else {
        toast.error("Erro ao criar relatorio.");
      }
    },
  });

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: () => deleteReport(deletingReport!.id),
    onSuccess: () => {
      toast.success("Relatorio excluido com sucesso.");
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      setDeletingReport(null);
    },
    onError: () => {
      toast.error("Erro ao excluir relatorio.");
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
      a.download = disposition?.match(/filename="(.+)"/)?.[1] ?? "relatorio.pdf";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(blobUrl);
    } catch {
      console.error("Erro ao baixar PDF");
    }
  }

  // Edit view
  if (viewMode === "edit") {
    if (isLoadingReport || !editingReport) {
      return (
        <div>
          <div className="mb-8">
            <div className="mb-3 h-4 w-32 animate-pulse rounded bg-[#0c1228]" />
            <div className="h-6 w-48 animate-pulse rounded bg-[#0c1228]" />
          </div>
          <div className="flex flex-col gap-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <div
                key={i}
                className="h-16 animate-pulse rounded-lg bg-[#0c1228]"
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
    <div>
      <div className="mb-8 flex items-center justify-between">
        <h1 className="page-title">Relatórios</h1>
        <Button
          className="bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90"
          onClick={() => setShowCreate(true)}
        >
          <Plus className="mr-1 size-4" />
          Novo Relatorio
        </Button>
      </div>

      {/* Filters */}
      <div className="mb-6 flex items-center gap-3">
        <Select value={clientFilter} onValueChange={setClientFilter}>
          <SelectTrigger className="w-48 border-[rgba(140,160,220,0.07)] bg-[#0c1228] text-white">
            <SelectValue placeholder="Todos os clientes" />
          </SelectTrigger>
          <SelectContent className="border-[rgba(140,160,220,0.07)] bg-[#0c1228]">
            <SelectItem
              value="all"
              className="text-white focus:bg-[#1a2540] focus:text-white"
            >
              Todos os clientes
            </SelectItem>
            {clients?.map((client) => (
              <SelectItem
                key={client.id}
                value={String(client.id)}
                className="text-white focus:bg-[#1a2540] focus:text-white"
              >
                {client.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-40 border-[rgba(140,160,220,0.07)] bg-[#0c1228] text-white">
            <SelectValue placeholder="Todos os status" />
          </SelectTrigger>
          <SelectContent className="border-[rgba(140,160,220,0.07)] bg-[#0c1228]">
            <SelectItem
              value="all"
              className="text-white focus:bg-[#1a2540] focus:text-white"
            >
              Todos
            </SelectItem>
            <SelectItem
              value="draft"
              className="text-white focus:bg-[#1a2540] focus:text-white"
            >
              Rascunho
            </SelectItem>
            <SelectItem
              value="published"
              className="text-white focus:bg-[#1a2540] focus:text-white"
            >
              Publicado
            </SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Empty state */}
      {!isLoadingReports && (!reports || reports.length === 0) ? (
        <div className="flex flex-col items-center justify-center py-24 text-center">
          <div className="mb-4 flex size-16 items-center justify-center rounded-full bg-[#0c1228]">
            <FileText className="size-8 text-[#6a8099]" />
          </div>
          <h2 className="mb-2 text-xl font-semibold text-white">
            Nenhum relatorio encontrado
          </h2>
          <p className="mb-6 max-w-sm text-sm text-[#8fa3b8]">
            Crie seu primeiro relatorio para gerar um resumo completo dos
            ultimos 30 dias de monitoramento.
          </p>
          <Button
            className="bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90"
            onClick={() => setShowCreate(true)}
          >
            <Plus className="mr-1 size-4" />
            Novo Relatorio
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

      {/* Create Dialog */}
      <CreateReportDialog
        isOpen={showCreate}
        onClose={() => setShowCreate(false)}
        onSubmit={(clientId, aiPrefill) =>
          createMutation.mutate({ clientId, aiPrefill })
        }
        isCreating={createMutation.isPending}
      />

      {/* Delete Dialog */}
      <DeleteReportDialog
        report={deletingReport}
        isOpen={deletingReport !== null}
        onClose={() => setDeletingReport(null)}
        onConfirm={() => deleteMutation.mutate()}
        isDeleting={deleteMutation.isPending}
      />

      {/* Preview Dialog */}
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
