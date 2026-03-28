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
import { Badge } from "@/components/ui/badge";
import { SectionEditor } from "./SectionEditor";
import { PreviewDialog } from "./PreviewDialog";
import type { Report, ReportSectionUpdate } from "@/types";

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
    mutationFn: (data: { sections?: ReportSectionUpdate[]; status?: string }) =>
      updateReport(report.id, data),
    onSuccess: () => {
      toast.success("Relatorio salvo com sucesso.");
      setHasChanges(false);
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      queryClient.invalidateQueries({ queryKey: ["report", report.id] });
    },
    onError: () => {
      toast.error("Erro ao salvar relatorio.");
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
    <div>
      {/* Header */}
      <div className="mb-8 flex items-start justify-between">
        <div>
          <button
            onClick={onBack}
            className="mb-3 flex items-center gap-1 text-sm text-[#8fa3b8] transition-colors hover:text-white"
          >
            <ArrowLeft className="size-4" />
            Voltar para relatorios
          </button>
          <h1 className="text-xl font-semibold text-white">
            {report.client_name}
          </h1>
          <div className="mt-1 flex items-center gap-3 text-sm text-[#8fa3b8]">
            <span>
              {new Date(report.period_end + "Z").toLocaleDateString("pt-BR", {
                timeZone: "America/Sao_Paulo",
                month: "long",
                year: "numeric",
              })}
            </span>
            <Badge
              variant="outline"
              className={
                report.status === "published"
                  ? "border-[#5DCAA5]/30 text-[#5DCAA5]"
                  : "border-[#EF9F27]/30 text-[#EF9F27]"
              }
            >
              {report.status === "published" ? "Publicado" : "Rascunho"}
            </Badge>
            {report.security_score !== null && (
              <span className="text-[#0066FF] font-medium">
                Score: {report.security_score}
              </span>
            )}
            <span>{enabledCount} secoes ativas</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setShowPreview(true)}
            className="text-[#8fa3b8] hover:text-white"
          >
            <Eye className="mr-1 size-4" />
            Preview
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleDownloadPdf}
            className="text-[#8fa3b8] hover:text-white"
          >
            <Download className="mr-1 size-4" />
            PDF
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleSave}
            disabled={!hasChanges || saveMutation.isPending}
            className="border-[#283d58] text-white"
          >
            <Save className="mr-1 size-4" />
            {saveMutation.isPending ? "Salvando..." : "Salvar"}
          </Button>
          {report.status === "draft" && (
            <Button
              size="sm"
              onClick={handlePublish}
              disabled={saveMutation.isPending}
              className="bg-[#5DCAA5] text-white hover:bg-[#5DCAA5]/90"
            >
              <CheckCircle className="mr-1 size-4" />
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
