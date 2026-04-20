import { useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { getClientReports, downloadReportPdf } from "@/api/client-dashboard"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { Download, FileText, Loader2, FileSearch } from "lucide-react"
import { format } from "date-fns"
import { ptBR } from "date-fns/locale/pt-BR"
import { toast } from "sonner"
import type { ClientReportData } from "@/types"

/* ---------- Report row ---------- */

function ReportRow({ report }: { report: ClientReportData }) {
  const [downloading, setDownloading] = useState(false)

  async function handleDownload() {
    setDownloading(true)
    try {
      await downloadReportPdf(report.id)
    } catch {
      toast.error(
        "Erro ao baixar o relatório. Tente novamente em alguns instantes.",
      )
    } finally {
      setDownloading(false)
    }
  }

  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)] hover:border-white/10 transition-colors p-5">
      <div className="flex items-center gap-4">
        {/* Icon */}
        <div className="size-10 rounded-xl bg-[#84FF00]/10 flex items-center justify-center shrink-0">
          <FileText className="size-5 text-[#84FF00]" />
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <p className="text-sm font-medium text-white truncate">
              {report.title}
            </p>
            {report.is_auto_generated && (
              <Badge
                variant="outline"
                className="bg-[#84FF00]/10 text-[#84FF00] border-[#84FF00]/20 text-[10px] shrink-0"
              >
                Automatico
              </Badge>
            )}
          </div>
          <p className="text-xs text-gray-500 mt-0.5">
            Gerado em{" "}
            {format(new Date(report.created_at), "dd 'de' MMMM 'de' yyyy", {
              locale: ptBR,
            })}
          </p>
        </div>

        {/* Download button */}
        <Button
          variant="outline"
          size="sm"
          onClick={handleDownload}
          disabled={downloading}
          className="border-white/10 text-gray-300 hover:text-white hover:border-white/20 shrink-0"
        >
          {downloading ? (
            <Loader2 className="size-4 mr-2 animate-spin" />
          ) : (
            <Download className="size-4 mr-2" />
          )}
          Baixar PDF
        </Button>
      </div>
    </Card>
  )
}

/* ---------- Loading skeleton ---------- */

function ReportSkeleton() {
  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)] p-5">
      <div className="flex items-center gap-4">
        <Skeleton className="size-10 rounded-xl" />
        <div className="flex-1 space-y-2">
          <Skeleton className="h-4 w-2/3" />
          <Skeleton className="h-3 w-1/3" />
        </div>
        <Skeleton className="h-8 w-28 rounded-md" />
      </div>
    </Card>
  )
}

/* ---------- Empty state ---------- */

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center">
      <div className="size-14 rounded-2xl bg-[#84FF00]/10 flex items-center justify-center mb-4">
        <FileSearch className="size-7 text-[#84FF00]" />
      </div>
      <h2 className="text-lg font-semibold text-white mb-2">
        Nenhum relatório disponível
      </h2>
      <p className="text-sm text-gray-400 max-w-md leading-relaxed">
        Seus relatórios mensais serão gerados automaticamente no primeiro dia de
        cada mês. O primeiro relatório aparecerá aqui em breve.
      </p>
    </div>
  )
}

/* ---------- Main page component ---------- */

export function ClientReportsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["client-reports"],
    queryFn: getClientReports,
    staleTime: 5 * 60 * 1000,
  })

  const reports = data?.reports ?? []

  return (
    <div>
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">Relatórios</h1>
        {!isLoading && reports.length > 0 && (
          <p className="text-sm text-gray-400 mt-1">
            {reports.length} relatório{reports.length !== 1 ? "s" : ""}{" "}
            disponíve{reports.length !== 1 ? "is" : "l"}
          </p>
        )}
      </div>

      {/* Report list */}
      <div className="space-y-3">
        {isLoading ? (
          <>
            <ReportSkeleton />
            <ReportSkeleton />
            <ReportSkeleton />
          </>
        ) : reports.length === 0 ? (
          <EmptyState />
        ) : (
          reports.map((report) => (
            <ReportRow key={report.id} report={report} />
          ))
        )}
      </div>
    </div>
  )
}
