import { useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { getClientAlerts } from "@/api/client-dashboard"
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { ChevronDown, HelpCircle, ShieldAlert } from "lucide-react"
import { formatDistanceToNow } from "date-fns"
import { ptBR } from "date-fns/locale/pt-BR"
import type { ClientAlertData } from "@/types"

/* ---------- Severity badge config ---------- */

const SEVERITY_STYLES: Record<
  string,
  { bg: string; label: string }
> = {
  critical: {
    bg: "bg-red-500/10 text-red-400 border-red-500/20",
    label: "Crítico",
  },
  high: {
    bg: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    label: "Alto",
  },
  medium: {
    bg: "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
    label: "Médio",
  },
  low: {
    bg: "bg-gray-500/28 text-gray-400 border-gray-500/45",
    label: "Baixo",
  },
  info: {
    bg: "bg-blue-500/10 text-blue-400 border-blue-500/20",
    label: "Info",
  },
}

function SeverityBadge({ severity }: { severity: string }) {
  const style = SEVERITY_STYLES[severity] ?? SEVERITY_STYLES.info
  return (
    <span
      className={`inline-flex items-center justify-center rounded border px-2 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider ${style.bg}`}
    >
      {style.label}
    </span>
  )
}

/* ---------- Alert row with inline remediation ---------- */

function AlertRow({ alert }: { alert: ClientAlertData }) {
  return (
    <Collapsible>
      <CollapsibleTrigger asChild>
        <button
          type="button"
          className="w-full text-left bg-[#0B1221] border border-white/5 rounded-xl p-4 hover:border-white/10 transition-colors cursor-pointer group"
        >
          <div className="flex items-center gap-4">
            {/* Severity badge */}
            <SeverityBadge severity={alert.severity} />

            {/* Content */}
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">
                {alert.title}
              </p>
              <p className="text-xs text-gray-500 mt-0.5">
                {formatDistanceToNow(new Date(alert.created_at), {
                  addSuffix: true,
                  locale: ptBR,
                })}
              </p>
            </div>

            {/* Expand indicator */}
            <div className="flex items-center gap-1.5 text-xs font-medium text-gray-400 group-hover:text-[#0066FF] transition-colors">
              <HelpCircle className="size-3.5" />
              <span>O que fazer?</span>
              <ChevronDown className="size-3.5 transition-transform group-data-[state=open]:rotate-180" />
            </div>
          </div>
        </button>
      </CollapsibleTrigger>

      {/* Remediation content */}
      <CollapsibleContent>
        <div className="mx-0 mt-1 bg-[#0066FF]/5 border border-[#0066FF]/10 rounded-xl p-4">
          <p className="text-sm text-gray-300 leading-relaxed">
            {alert.recommended_action ??
              "Nenhuma sugestão de remediação disponível para este alerta."}
          </p>
        </div>
      </CollapsibleContent>
    </Collapsible>
  )
}

/* ---------- Loading skeleton ---------- */

function AlertSkeleton() {
  return (
    <div className="bg-[#0B1221] border border-white/5 rounded-xl p-4">
      <div className="flex items-center gap-4">
        <Skeleton className="h-5 w-16 rounded" />
        <div className="flex-1 space-y-2">
          <Skeleton className="h-4 w-3/4" />
          <Skeleton className="h-3 w-24" />
        </div>
        <Skeleton className="h-7 w-28 rounded-lg" />
      </div>
    </div>
  )
}

/* ---------- Empty state ---------- */

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center">
      <div className="size-14 rounded-2xl bg-emerald-500/10 flex items-center justify-center mb-4">
        <ShieldAlert className="size-7 text-emerald-400" />
      </div>
      <h2 className="text-lg font-semibold text-white mb-2">
        Nenhum alerta ativo
      </h2>
      <p className="text-sm text-gray-400 max-w-md leading-relaxed">
        Sua infraestrutura está operando normalmente. Alertas aparecerão aqui
        quando detectarmos algo que precisa da sua atenção.
      </p>
    </div>
  )
}

/* ---------- Main page component ---------- */

export function AlertsPage() {
  const [severityFilter, setSeverityFilter] = useState<string>("all")

  const { data, isLoading } = useQuery({
    queryKey: ["client-alerts", severityFilter],
    queryFn: () =>
      getClientAlerts({
        severity: severityFilter === "all" ? undefined : severityFilter,
        limit: 100,
      }),
    staleTime: 5 * 60 * 1000,
  })

  const alerts = data?.alerts ?? []
  const total = data?.total ?? 0

  return (
    <div>
      {/* Header + Filter */}
      <div className="flex items-end justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Alertas</h1>
          {!isLoading && (
            <p className="text-sm text-gray-400 mt-1">
              {total === 0
                ? "Nenhum alerta encontrado"
                : `${total} alerta${total !== 1 ? "s" : ""} encontrado${total !== 1 ? "s" : ""}`}
            </p>
          )}
        </div>

        {/* Severity filter */}
        <Select value={severityFilter} onValueChange={setSeverityFilter}>
          <SelectTrigger className="w-[160px] bg-[#0B1221] border-white/10 text-gray-300">
            <SelectValue placeholder="Filtrar severidade" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todos</SelectItem>
            <SelectItem value="critical">Crítico</SelectItem>
            <SelectItem value="high">Alto</SelectItem>
            <SelectItem value="medium">Médio</SelectItem>
            <SelectItem value="low">Baixo</SelectItem>
            <SelectItem value="info">Info</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Alert list */}
      <div className="space-y-3">
        {isLoading ? (
          <>
            <AlertSkeleton />
            <AlertSkeleton />
            <AlertSkeleton />
            <AlertSkeleton />
            <AlertSkeleton />
          </>
        ) : alerts.length === 0 ? (
          <EmptyState />
        ) : (
          alerts.map((alert) => <AlertRow key={alert.id} alert={alert} />)
        )}
      </div>
    </div>
  )
}
