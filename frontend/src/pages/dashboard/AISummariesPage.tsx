import { useQuery } from "@tanstack/react-query"
import {
  getClientAISummaries,
  getClientMonthlyAdvisors,
} from "@/api/client-dashboard"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { BrainCircuit, CalendarDays, Sparkles } from "lucide-react"
import { format } from "date-fns"
import { ptBR } from "date-fns/locale/pt-BR"
import type { AISummaryData, MonthlyAdvisorData } from "@/types"

/* ---------- Helper: split content into sections ---------- */

function splitContent(content: string): {
  happened: string | null
  action: string | null
} {
  // Look for "O que fazer" heading in the content
  const markers = [
    "O que fazer",
    "o que fazer",
    "**O que fazer**",
    "## O que fazer",
    "### O que fazer",
  ]

  for (const marker of markers) {
    const idx = content.indexOf(marker)
    if (idx > 0) {
      return {
        happened: content.slice(0, idx).trim(),
        action: content.slice(idx).trim(),
      }
    }
  }

  // No split marker found -- show as single block
  return { happened: null, action: null }
}

/* ---------- Daily Summary Card ---------- */

function DailySummaryCard({ summary }: { summary: AISummaryData }) {
  const dateFormatted = format(
    new Date(summary.generated_at),
    "dd 'de' MMMM 'de' yyyy",
    { locale: ptBR },
  )
  // splitContent result is currently unused by the rendered layout but kept
  // called here to preserve parity with older UX drafts. Ignore unused vars.
  void splitContent(summary.content)

  return (
    <div className="bg-[#0D1117] border border-white/5 rounded-2xl p-6 hover:border-white/10 transition-colors">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="size-9 rounded-xl bg-[#00C853]/10 flex items-center justify-center">
            <BrainCircuit className="size-4 text-[#00C853]" />
          </div>
          <div>
            <p className="text-sm font-semibold text-white">{dateFormatted}</p>
            <p className="text-xs text-gray-500">
              Gerado em{" "}
              {format(new Date(summary.generated_at), "HH:mm", {
                locale: ptBR,
              })}
            </p>
          </div>
        </div>
        {summary.model_used && (
          <Badge
            variant="outline"
            className="bg-[#00C853]/10 text-[#00C853] border-[#00C853]/20 text-[10px]"
          >
            IA
          </Badge>
        )}
      </div>

      {/* Content -- split into labeled sections */}
      <div className="text-sm text-gray-300 leading-relaxed space-y-3">
        {summary.content
          .split(/(?=Vis[aã]o Geral:|Eventos Cr[ií]ticos:|Tend[eê]ncias:|Recomenda[cç][oõ]es:|O que fazer|O que aconteceu)/)
          .filter(Boolean)
          .map((section, i) => {
            const match = section.match(/^([^:]+:)\s*/)
            if (match) {
              return (
                <div key={i}>
                  <p className="text-xs font-semibold text-[#00C853] uppercase tracking-wide mb-1">
                    {match[1]}
                  </p>
                  <p>{section.slice(match[0].length)}</p>
                </div>
              )
            }
            return <p key={i}>{section}</p>
          })}
      </div>
    </div>
  )
}

/* ---------- Monthly Advisor Card ---------- */

interface AdvisorPriority {
  rank: number
  title: string
  description: string
  impact: "high" | "medium" | "low"
  action: string
}

interface AdvisorContent {
  priorities: AdvisorPriority[]
  summary: string
  score_trajectory: "melhorando" | "estavel" | "piorando"
}

function parseAdvisorContent(content: string): AdvisorContent | null {
  try {
    const parsed = JSON.parse(content)
    if (parsed.priorities && parsed.summary) return parsed
    return null
  } catch {
    return null
  }
}

const impactStyles: Record<string, { label: string; className: string }> = {
  high: { label: "Alto", className: "bg-red-500/10 text-red-400 border-red-500/20" },
  medium: { label: "Médio", className: "bg-amber-500/10 text-amber-400 border-amber-500/20" },
  low: { label: "Baixo", className: "bg-emerald-500/10 text-emerald-400 border-emerald-500/20" },
}

const trajectoryStyles: Record<string, { label: string; className: string }> = {
  melhorando: { label: "Melhorando", className: "text-emerald-400" },
  estavel: { label: "Estável", className: "text-gray-400" },
  piorando: { label: "Piorando", className: "text-red-400" },
}

function MonthlyAdvisorCard({ advisor }: { advisor: MonthlyAdvisorData }) {
  const dateFormatted = format(
    new Date(advisor.generated_at),
    "MMMM 'de' yyyy",
    { locale: ptBR },
  )

  const parsed = parseAdvisorContent(advisor.content)

  return (
    <div className="bg-[#0D1117] border border-white/5 rounded-2xl p-6 hover:border-white/10 transition-colors">
      {/* Header */}
      <div className="flex items-center gap-3 mb-5">
        <div className="size-9 rounded-xl bg-emerald-500/10 flex items-center justify-center">
          <CalendarDays className="size-4 text-emerald-400" />
        </div>
        <div className="flex-1">
          <p className="text-sm font-semibold text-white capitalize">
            {dateFormatted}
          </p>
          <p className="text-xs text-gray-500">AI Security Advisor</p>
        </div>
        {parsed && (
          <span className={`text-xs font-semibold ${trajectoryStyles[parsed.score_trajectory]?.className ?? "text-gray-400"}`}>
            Tendência: {trajectoryStyles[parsed.score_trajectory]?.label ?? parsed.score_trajectory}
          </span>
        )}
      </div>

      {parsed ? (
        <>
          {/* Summary */}
          <div className="mb-5 p-4 rounded-xl bg-white/[0.02] border border-white/[0.06]">
            <p className="text-xs font-semibold text-[#00C853] uppercase tracking-wide mb-2">
              Resumo Executivo
            </p>
            <p className="text-sm text-gray-300 leading-relaxed">
              {parsed.summary}
            </p>
          </div>

          {/* Priorities */}
          <p className="text-xs font-semibold text-[#00C853] uppercase tracking-wide mb-3">
            Prioridades
          </p>
          <div className="space-y-3">
            {parsed.priorities
              .sort((a, b) => a.rank - b.rank)
              .map((priority) => {
                const impact = impactStyles[priority.impact]
                return (
                  <div key={priority.rank} className="flex items-start gap-3">
                    <span className="shrink-0 size-6 rounded-full bg-[#00C853]/10 flex items-center justify-center text-xs font-medium text-[#00C853]">
                      {priority.rank}
                    </span>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <p className="text-sm font-semibold text-white">
                          {priority.title}
                        </p>
                        {impact && (
                          <Badge
                            variant="outline"
                            className={`text-[10px] ${impact.className}`}
                          >
                            {impact.label}
                          </Badge>
                        )}
                      </div>
                      <p className="text-sm text-gray-400 leading-relaxed mb-1">
                        {priority.description}
                      </p>
                      <p className="text-xs text-[#00C853]/80">
                        → {priority.action}
                      </p>
                    </div>
                  </div>
                )
              })}
          </div>
        </>
      ) : (
        /* Fallback for plain-text content */
        <div className="text-sm text-gray-300 leading-relaxed">
          {advisor.content}
        </div>
      )}
    </div>
  )
}

function detectSeverity(
  text: string,
): { label: string; className: string } | null {
  const lower = text.toLowerCase()
  if (
    lower.includes("critico") ||
    lower.includes("critical") ||
    lower.includes("urgente")
  )
    return {
      label: "Crítico",
      className: "bg-red-500/10 text-red-400 border-red-500/20",
    }
  if (lower.includes("alto") || lower.includes("high"))
    return {
      label: "Alto",
      className: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    }
  if (lower.includes("medio") || lower.includes("medium"))
    return {
      label: "Médio",
      className: "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
    }
  return null
}

/* ---------- Loading skeletons ---------- */

function SummaryCardSkeleton() {
  return (
    <div className="bg-[#0D1117] border border-white/5 rounded-2xl p-6">
      <div className="flex items-center gap-3 mb-4">
        <Skeleton className="size-9 rounded-xl" />
        <div>
          <Skeleton className="h-4 w-40 mb-1" />
          <Skeleton className="h-3 w-24" />
        </div>
      </div>
      <Skeleton className="h-4 w-full mb-2" />
      <Skeleton className="h-4 w-full mb-2" />
      <Skeleton className="h-4 w-5/6 mb-2" />
      <Skeleton className="h-4 w-3/4" />
    </div>
  )
}

/* ---------- Empty state ---------- */

function EmptyState({ tab }: { tab: "daily" | "monthly" }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center">
      <div className="size-14 rounded-2xl bg-[#00C853]/10 flex items-center justify-center mb-4">
        <Sparkles className="size-7 text-[#00C853]" />
      </div>
      <h2 className="text-lg font-semibold text-white mb-2">
        Nenhum resumo disponível
      </h2>
      <p className="text-sm text-gray-400 max-w-md leading-relaxed">
        {tab === "daily"
          ? "Resumos diários da IA serão gerados após o primeiro ciclo de monitoramento do seu domínio. Isso geralmente leva 24 horas."
          : "O Advisor Mensal de Segurança é gerado no início de cada mês com recomendações priorizadas baseadas nos dados de monitoramento acumulados."}
      </p>
    </div>
  )
}

/* ---------- Monthly Advisor empty state (Phase 14 D-08) ---------- */

// Phase 14 D-08: keep the tab visible even when empty — tell the user
// EXACTLY when the first advisor will be generated. The next run is
// scheduled by Celery Beat at the 1st of the next month at 07:00 UTC
// (see backend/app/celery_app.py generate-monthly-advisors entry).
function MonthlyAdvisorEmptyState() {
  const now = new Date()
  const nextFirstOfMonth = new Date(now.getFullYear(), now.getMonth() + 1, 1)
  const formatted = format(nextFirstOfMonth, "dd 'de' MMMM 'de' yyyy", {
    locale: ptBR,
  })

  return (
    <div className="rounded-2xl border border-white/5 bg-[#0A1024] p-10 text-center">
      <div className="mx-auto mb-4 size-14 rounded-2xl bg-[#0066FF]/10 flex items-center justify-center">
        <BrainCircuit className="size-7 text-[#0066FF]" />
      </div>
      <h2 className="text-lg font-semibold text-white mb-2">
        Seu primeiro Monthly Advisor será gerado em {formatted}
      </h2>
      <p className="text-sm text-gray-400 max-w-md mx-auto leading-relaxed">
        Enquanto isso, acompanhe seus alertas diários e o resumo da IA na aba
        Diários.
      </p>
    </div>
  )
}

/* ---------- Main page component ---------- */

export function AISummariesPage() {
  const { data: dailyData, isLoading: dailyLoading } = useQuery({
    queryKey: ["client-ai-daily"],
    queryFn: () => getClientAISummaries(30),
    staleTime: 5 * 60 * 1000,
  })

  const { data: monthlyData, isLoading: monthlyLoading } = useQuery({
    queryKey: ["client-ai-monthly"],
    queryFn: () => getClientMonthlyAdvisors(12),
    staleTime: 5 * 60 * 1000,
  })

  const dailySummaries = dailyData?.summaries ?? []
  const monthlyAdvisors = monthlyData?.advisors ?? []

  return (
    <div>
      {/* Page header */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-white">Resumos da IA</h1>
        <p className="text-sm text-gray-400 mt-1">
          Análises automáticas da sua postura de segurança.
        </p>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="daily">
        <TabsList className="bg-[#0D1117] border border-white/5 mb-6">
          <TabsTrigger
            value="daily"
            className="data-active:bg-[#00C853]/10 data-active:text-[#00C853]"
          >
            <BrainCircuit className="size-4 mr-1.5" />
            Diários
          </TabsTrigger>
          <TabsTrigger
            value="monthly"
            className="data-active:bg-[#00C853]/10 data-active:text-[#00C853]"
          >
            <CalendarDays className="size-4 mr-1.5" />
            Advisor Mensal
          </TabsTrigger>
        </TabsList>

        {/* Daily Summaries Tab */}
        <TabsContent value="daily">
          <div className="space-y-4">
            {dailyLoading ? (
              <>
                <SummaryCardSkeleton />
                <SummaryCardSkeleton />
                <SummaryCardSkeleton />
              </>
            ) : dailySummaries.length === 0 ? (
              <EmptyState tab="daily" />
            ) : (
              dailySummaries.map((summary) => (
                <DailySummaryCard key={summary.id} summary={summary} />
              ))
            )}
          </div>
        </TabsContent>

        {/* Monthly Advisor Tab */}
        <TabsContent value="monthly">
          <div className="space-y-4">
            {monthlyLoading ? (
              <>
                <SummaryCardSkeleton />
                <SummaryCardSkeleton />
                <SummaryCardSkeleton />
              </>
            ) : monthlyAdvisors.length === 0 ? (
              <MonthlyAdvisorEmptyState />
            ) : (
              monthlyAdvisors.map((advisor) => (
                <MonthlyAdvisorCard key={advisor.id} advisor={advisor} />
              ))
            )}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}
