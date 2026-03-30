import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import {
  FileText,
  Pencil,
  Trash2,
  Download,
  Eye,
  CheckCircle2,
  Clock,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import type { ReportListItem } from "@/types";

interface ReportListProps {
  reports: ReportListItem[];
  isLoading: boolean;
  onEdit: (id: number) => void;
  onDelete: (report: ReportListItem) => void;
  onPreview: (id: number) => void;
  onDownloadPdf: (id: number) => void;
}

function formatPeriod(_start: string, end: string): string {
  const d = new Date(end + "Z");
  return d.toLocaleDateString("pt-BR", {
    timeZone: "America/Sao_Paulo",
    month: "long",
    year: "numeric",
  });
}

function ScoreBadge({ score }: { score: number | null }) {
  if (score === null) {
    return (
      <div className="flex flex-col items-center justify-center w-14 h-14 rounded-lg bg-bg-surface border border-border">
        <span className="text-sm text-text-muted">&mdash;</span>
      </div>
    );
  }

  const color =
    score >= 90
      ? "bg-status-ok/10 border-status-ok/20 text-status-ok"
      : score >= 70
        ? "bg-accent/10 border-accent/20 text-accent"
        : score >= 50
          ? "bg-status-warn/10 border-status-warn/20 text-status-warn"
          : "bg-status-crit/10 border-status-crit/20 text-status-crit";

  return (
    <div
      className={`flex flex-col items-center justify-center w-14 h-14 rounded-lg border ${color}`}
    >
      <span className="font-heading text-lg font-bold leading-none">
        {score}
      </span>
      <span className="text-[9px] uppercase tracking-wider text-text-muted font-medium mt-0.5">
        score
      </span>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  if (status === "published") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md bg-status-ok/10 border border-status-ok/20 px-2.5 py-1 text-xs font-semibold text-status-ok">
        <CheckCircle2 className="size-3" />
        Publicado
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md bg-status-warn/10 border border-status-warn/20 px-2.5 py-1 text-xs font-semibold text-status-warn">
      <Clock className="size-3" />
      Rascunho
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
            className="h-24 animate-pulse rounded-xl bg-bg-card border border-border"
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
          className="group flex items-center gap-5 rounded-xl border border-border bg-bg-card p-5 transition-all duration-150 hover:bg-bg-hover hover:border-border-hover"
        >
          {/* Document Icon */}
          <div
            className={`flex size-11 shrink-0 items-center justify-center rounded-lg ${
              report.status === "published"
                ? "bg-status-ok/10 text-status-ok"
                : "bg-status-warn/10 text-status-warn"
            }`}
          >
            <FileText className="size-5" />
          </div>

          {/* Info */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-3 mb-1">
              <span className="font-heading text-[15px] font-semibold text-text-primary truncate">
                {report.client_name}
              </span>
              <StatusBadge status={report.status} />
            </div>
            <div className="flex items-center gap-3 text-xs text-text-secondary">
              <span>
                {formatPeriod(report.period_start, report.period_end)}
              </span>
              <span className="text-text-dim">&middot;</span>
              <span>
                Criado{" "}
                {formatDistanceToNow(new Date(report.created_at), {
                  addSuffix: true,
                  locale: ptBR,
                })}
              </span>
            </div>
          </div>

          {/* Score */}
          <ScoreBadge score={report.security_score} />

          {/* Actions */}
          <div className="flex items-center gap-1.5 opacity-40 transition-opacity duration-150 group-hover:opacity-100">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onPreview(report.id)}
              className="size-8 text-text-secondary hover:text-text-primary hover:bg-bg-surface"
              title="Preview"
            >
              <Eye className="size-4" />
            </Button>
            <Button
              size="sm"
              onClick={() => onDownloadPdf(report.id)}
              className="h-8 bg-accent/10 text-accent border border-accent/20 hover:bg-accent hover:text-white gap-1.5 text-xs font-semibold px-3 transition-colors"
            >
              <Download className="size-3.5" />
              PDF
            </Button>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onEdit(report.id)}
              className="size-8 text-text-secondary hover:text-accent hover:bg-accent/10"
              title="Editar"
            >
              <Pencil className="size-4" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onDelete(report)}
              className="size-8 text-text-secondary hover:text-status-crit hover:bg-status-crit/10"
              title="Excluir"
            >
              <Trash2 className="size-4" />
            </Button>
          </div>
        </div>
      ))}

      {reports.length > 0 && (
        <div className="list-end-indicator">
          {reports.length} relatório{reports.length !== 1 ? "s" : ""}{" "}
          encontrado{reports.length !== 1 ? "s" : ""}
        </div>
      )}
    </div>
  );
}
