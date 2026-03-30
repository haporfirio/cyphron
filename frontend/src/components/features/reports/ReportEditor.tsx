import { useState, useCallback } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import {
  ArrowLeft,
  Save,
  Eye,
  Download,
  CheckCircle,
} from "lucide-react";
import { updateReport, getPreviewUrl, getPdfUrl } from "@/api/reports";
import { Button } from "@/components/ui/button";
import { SectionEditor } from "./SectionEditor";
import { PreviewDialog } from "./PreviewDialog";
import type { Report, ReportSectionUpdate, ReportStatus } from "@/types";

interface ReportEditorProps {
  report: Report;
  onBack: () => void;
}

export function ReportEditor({ report, onBack }: ReportEditorProps) {
  const queryClient = useQueryClient();
  const [sections, setSections] = useState(report.sections);
  const [showPreview, setShowPreview] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  const saveMutation = useMutation({
    mutationFn: (data: { sections?: ReportSectionUpdate[]; status?: ReportStatus }) =>
      updateReport(report.id, data),
    onSuccess: () => {
      toast.success("Relatório salvo com sucesso.");
      setHasChanges(false);
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      queryClient.invalidateQueries({ queryKey: ["report", report.id] });
    },
    onError: () => {
      toast.error("Erro ao salvar relatório.");
    },
  });

  const handleSectionChange = useCallback(
    (key: string, field: string, value: string | boolean) => {
      setSections((prev) =>
        prev.map((s) => (s.key === key ? { ...s, [field]: value } : s)),
      );
      setHasChanges(true);
    },
    [],
  );

  function handleSave() {
    saveMutation.mutate({
      sections: sections.map((s) => ({
        key: s.key,
        heading: s.heading,
        enabled: s.enabled,
        content: s.content,
      })),
    });
  }

  function handlePublish() {
    saveMutation.mutate({
      sections: sections.map((s) => ({
        key: s.key,
        heading: s.heading,
        enabled: s.enabled,
        content: s.content,
      })),
      status: "published",
    });
  }

  async function handleDownloadPdf() {
    try {
      const res = await fetch(getPdfUrl(report.id), { credentials: "include" });
      if (!res.ok) throw new Error("Falha ao gerar PDF");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const disposition = res.headers.get("Content-Disposition");
      a.download = disposition?.match(/filename="(.+)"/)?.[1] ?? "relatorio.pdf";
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      console.error("Erro ao baixar PDF");
    }
  }

  const enabledCount = sections.filter((s) => s.enabled).length;

  return (
    <div className="pb-12">
      {/* Header */}
      <div className="mb-8 flex items-start justify-between">
        <div>
          <button
            onClick={onBack}
            className="mb-3 flex items-center gap-1 text-sm text-text-secondary transition-colors hover:text-text-primary"
          >
            <ArrowLeft className="size-4" />
            Voltar para relatórios
          </button>
          <h1 className="font-heading text-xl font-semibold text-text-primary">
            {report.client_name}
          </h1>
          <div className="mt-1.5 flex items-center gap-3 text-sm text-text-secondary">
            <span>
              {new Date(report.period_end + "Z").toLocaleDateString("pt-BR", {
                timeZone: "America/Sao_Paulo",
                month: "long",
                year: "numeric",
              })}
            </span>
            <span
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-semibold ${
                report.status === "published"
                  ? "border-status-ok/30 text-status-ok"
                  : "border-status-warn/30 text-status-warn"
              }`}
            >
              {report.status === "published" ? "Publicado" : "Rascunho"}
            </span>
            {report.security_score !== null && (
              <span className="text-accent font-medium">
                Score: {report.security_score}
              </span>
            )}
            <span>{enabledCount} seções ativas</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setShowPreview(true)}
            className="text-text-secondary hover:text-text-primary hover:bg-bg-surface"
          >
            <Eye className="mr-1.5 size-4" />
            Preview
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleDownloadPdf}
            className="text-text-secondary hover:text-text-primary hover:bg-bg-surface"
          >
            <Download className="mr-1.5 size-4" />
            PDF
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleSave}
            disabled={!hasChanges || saveMutation.isPending}
            className="border-border text-text-primary hover:bg-bg-hover"
          >
            <Save className="mr-1.5 size-4" />
            {saveMutation.isPending ? "Salvando..." : "Salvar"}
          </Button>
          {report.status === "draft" && (
            <Button
              size="sm"
              onClick={handlePublish}
              disabled={saveMutation.isPending}
              className="bg-status-ok text-white hover:bg-status-ok/90"
            >
              <CheckCircle className="mr-1.5 size-4" />
              Publicar
            </Button>
          )}
        </div>
      </div>

      {/* Sections */}
      <div className="flex flex-col gap-3">
        {sections.map((section, idx) => (
          <SectionEditor
            key={section.key}
            section={section}
            index={idx}
            onChange={handleSectionChange}
          />
        ))}
      </div>

      {/* Preview Dialog */}
      <PreviewDialog
        isOpen={showPreview}
        onClose={() => setShowPreview(false)}
        previewUrl={getPreviewUrl(report.id)}
        onDownloadPdf={handleDownloadPdf}
      />
    </div>
  );
}
