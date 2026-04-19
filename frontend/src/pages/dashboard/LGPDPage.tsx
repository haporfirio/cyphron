import { useQuery } from "@tanstack/react-query"
import { getClientLGPD } from "@/api/client-dashboard"
import { Card } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import { Skeleton } from "@/components/ui/skeleton"
import { Check, AlertTriangle, XCircle, ShieldCheck } from "lucide-react"
import type { LGPDArticleStatus, LGPDMonitorMapping } from "@/types"

/* ---------- Compliance badge ---------- */

const COMPLIANCE_CONFIG: Record<
  string,
  { icon: React.ElementType; bg: string; label: string }
> = {
  conforme: {
    icon: Check,
    bg: "bg-emerald-500/10 text-emerald-400",
    label: "Conforme",
  },
  parcial: {
    icon: AlertTriangle,
    bg: "bg-amber-500/10 text-amber-400",
    label: "Parcial",
  },
  nao_conforme: {
    icon: XCircle,
    bg: "bg-red-500/10 text-red-400",
    label: "Não Conforme",
  },
}

function ComplianceBadge({ status }: { status: string }) {
  const config = COMPLIANCE_CONFIG[status] ?? COMPLIANCE_CONFIG.parcial
  const Icon = config.icon
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ${config.bg}`}
    >
      <Icon className="size-3.5" />
      {config.label}
    </span>
  )
}

/* ---------- Monitor status dot ---------- */

const STATUS_DOT_COLORS: Record<string, string> = {
  ok: "bg-emerald-400",
  warn: "bg-amber-400",
  crit: "bg-red-400",
  pending: "bg-gray-500 animate-pulse",
}

function MonitorStatusRow({ monitor }: { monitor: LGPDMonitorMapping }) {
  const dotColor = STATUS_DOT_COLORS[monitor.status] ?? STATUS_DOT_COLORS.pending
  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <div className="flex items-center gap-2 py-1">
            <span className={`size-2 rounded-full shrink-0 ${dotColor}`} />
            <span className="text-xs text-gray-400 truncate">
              {monitor.label}
            </span>
          </div>
        </TooltipTrigger>
        <TooltipContent>
          <p className="text-xs">
            {monitor.status === "ok" && "Ativo e funcionando"}
            {monitor.status === "warn" && "Requer atenção"}
            {monitor.status === "crit" && "Problema detectado"}
            {monitor.status === "pending" && "Aguardando ativação"}
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  )
}

/* ---------- Progress bar color ---------- */

function getProgressColor(percentage: number): string {
  if (percentage >= 100) return "[&_[data-slot=progress-indicator]]:bg-emerald-500"
  if (percentage >= 50) return "[&_[data-slot=progress-indicator]]:bg-amber-500"
  return "[&_[data-slot=progress-indicator]]:bg-red-500"
}

/* ---------- Article card ---------- */

function LGPDArticleCard({ article }: { article: LGPDArticleStatus }) {
  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)] hover:border-white/10 transition-colors p-5 flex flex-col">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="text-lg font-bold text-white">{article.article}</h3>
          <p className="text-sm font-medium text-gray-300 mt-0.5">
            {article.title}
          </p>
        </div>
        <ComplianceBadge status={article.compliance_status} />
      </div>

      {/* Description */}
      <p className="text-xs text-gray-500 leading-relaxed mb-4">
        {article.description}
      </p>

      {/* Monitors */}
      <div className="flex-1 mb-4">
        <p className="text-[10px] font-medium text-gray-500 uppercase tracking-wider mb-2">
          Monitoramentos
        </p>
        <div className="space-y-0.5">
          {article.monitors.map((monitor) => (
            <MonitorStatusRow
              key={monitor.monitor_type}
              monitor={monitor}
            />
          ))}
        </div>
      </div>

      {/* Progress */}
      <div>
        <div className="flex items-center justify-between mb-1.5">
          <span className="text-[10px] font-medium text-gray-500 uppercase tracking-wider">
            Conformidade
          </span>
          <span className="text-xs font-medium text-gray-300">
            {article.compliance_percentage}%
          </span>
        </div>
        <Progress
          value={article.compliance_percentage}
          className={`h-1.5 bg-white/5 ${getProgressColor(article.compliance_percentage)}`}
        />
      </div>
    </Card>
  )
}

/* ---------- Loading skeleton ---------- */

function CardSkeleton() {
  return (
    <Card className="bg-[#0c1228] border-[rgba(140,160,220,0.07)] p-5">
      <div className="flex items-start justify-between mb-3">
        <div className="space-y-2">
          <Skeleton className="h-5 w-16" />
          <Skeleton className="h-4 w-40" />
        </div>
        <Skeleton className="h-6 w-24 rounded-full" />
      </div>
      <Skeleton className="h-3 w-full mb-1" />
      <Skeleton className="h-3 w-3/4 mb-4" />
      <div className="space-y-2 mb-4">
        <Skeleton className="h-3 w-1/2" />
        <Skeleton className="h-3 w-2/3" />
        <Skeleton className="h-3 w-1/3" />
      </div>
      <Skeleton className="h-1.5 w-full rounded-full" />
    </Card>
  )
}

/* ---------- Empty state ---------- */

function EmptyState() {
  return (
    <div className="col-span-2 flex flex-col items-center justify-center py-20 text-center">
      <div className="size-14 rounded-2xl bg-emerald-500/10 flex items-center justify-center mb-4">
        <ShieldCheck className="size-7 text-emerald-400" />
      </div>
      <h2 className="text-lg font-semibold text-white mb-2">
        Monitoramento em preparação
      </h2>
      <p className="text-sm text-gray-400 max-w-md leading-relaxed">
        O status de conformidade LGPD será calculado assim que os monitoramentos
        do seu domínio estiverem ativos.
      </p>
    </div>
  )
}

/* ---------- Main page component ---------- */

export function LGPDPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["client-lgpd"],
    queryFn: getClientLGPD,
    staleTime: 5 * 60 * 1000,
  })

  const articles = data?.articles ?? []

  return (
    <div>
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">Conformidade LGPD</h1>
        <p className="text-sm text-gray-400 mt-1">
          Status de conformidade baseado nos seus monitoramentos ativos.
        </p>
      </div>

      {/* Article cards grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 md:gap-6">
        {isLoading ? (
          <>
            <CardSkeleton />
            <CardSkeleton />
            <CardSkeleton />
            <CardSkeleton />
          </>
        ) : articles.length === 0 ? (
          <EmptyState />
        ) : (
          articles.map((article) => (
            <LGPDArticleCard key={article.article} article={article} />
          ))
        )}
      </div>
    </div>
  )
}
