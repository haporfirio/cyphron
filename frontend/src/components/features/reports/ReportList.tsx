import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import { FileText, Pencil, Trash2, Download, Eye } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import type { ReportListItem } from "@/types";

interface ReportListProps {
  reports: ReportListItem[];
  isLoading: boolean;
  onEdit: (id: number) => void;
  onDelete: (report: ReportListItem) => void;
  onPreview: (id: number) => void;
  onDownloadPdf: (id: number) => void;
}

function formatPeriod(start: string, end: string): string {
  const d = new Date(end);
  return d.toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
}

function ScorePill({ score }: { score: number | null }) {
  if (score === null) return null;
  const color =
    score >= 90
      ? "bg-[#5DCAA5]/15 text-[#5DCAA5]"
      : score >= 70
        ? "bg-[#0066FF]/15 text-[#0066FF]"
        : score >= 50
          ? "bg-[#EF9F27]/15 text-[#EF9F27]"
          : "bg-[#E24B4A]/15 text-[#E24B4A]";
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${color}`}
    >
      {score}
    </span>
  );
}

export function ReportList({
  reports,
  isLoading,
  onEdit,
  onDelete,
  onPreview,
  onDownloadPdf,
}: ReportListProps) {
  if (isLoading) {
    return (
      <div className="flex flex-col gap-3">
        {[1, 2, 3].map((i) => (
          <div
            key={i}
            className="h-20 animate-pulse rounded-lg bg-[#141f35]"
          />
        ))}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {reports.map((report) => (
        <div
          key={report.id}
          className="flex items-center justify-between rounded-lg border border-[#283d58] bg-[#141f35] p-4 transition-colors hover:bg-[#1b2b42]/50"
        >
          <div className="flex items-center gap-4">
            <div className="flex size-10 items-center justify-center rounded-lg bg-[#0066FF]/10">
              <FileText className="size-5 text-[#0066FF]" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-white">
                  {report.client_name}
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
                <ScorePill score={report.security_score} />
              </div>
              <div className="mt-0.5 flex items-center gap-3 text-xs text-[#8fa3b8]">
                <span>
                  Periodo: {formatPeriod(report.period_start, report.period_end)}
                </span>
                <span>
                  Criado{" "}
                  {formatDistanceToNow(new Date(report.created_at), {
                    addSuffix: true,
                    locale: ptBR,
                  })}
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-1">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onPreview(report.id)}
              className="text-[#8fa3b8] hover:text-white"
              title="Preview"
            >
              <Eye className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onDownloadPdf(report.id)}
              className="text-[#8fa3b8] hover:text-white"
              title="Exportar PDF"
            >
              <Download className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onEdit(report.id)}
              className="text-[#8fa3b8] hover:text-white"
              title="Editar"
            >
              <Pencil className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onDelete(report)}
              className="text-[#8fa3b8] hover:text-[#E24B4A]"
              title="Excluir"
            >
              <Trash2 className="size-4" />
            </Button>
          </div>
        </div>
      ))}
    </div>
  );
}
