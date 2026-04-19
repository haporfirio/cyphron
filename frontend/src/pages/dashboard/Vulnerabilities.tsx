/**
 * Phase 14 — Client CVE dashboard page (VULN-01 / D-01..D-05).
 *
 * Renders CVE findings grouped by detected technology with collapse per group.
 * Filters (severity, technology) are applied server-side via query params.
 * Overview.tsx is intentionally NOT touched (grid-cols-4 preserved per D-01).
 */
import { useMemo, useState } from "react"
import { useQuery } from "@tanstack/react-query"
import {
  ChevronDown,
  ExternalLink,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react"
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
import {
  getClientCves,
  type CveFindingData,
  type CveSeverity,
  type TechnologyCveGroup,
} from "@/api/client-dashboard"

/* ---------- Severity badge config (aligned with AlertsPage palette) ---------- */

const SEVERITY_STYLES: Record<
  CveSeverity,
  { bg: string; label: string }
> = {
  CRITICAL: {
    bg: "bg-red-500/10 text-red-400 border-red-500/20",
    label: "Crítico",
  },
  HIGH: {
    bg: "bg-amber-500/10 text-amber-400 border-amber-500/20",
    label: "Alto",
  },
  MEDIUM: {
    bg: "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
    label: "Médio",
  },
  LOW: {
    bg: "bg-gray-500/28 text-gray-400 border-gray-500/45",
    label: "Baixo",
  },
}

function SeverityBadge({ severity }: { severity: CveSeverity }) {
  const style = SEVERITY_STYLES[severity] ?? SEVERITY_STYLES.LOW
  return (
    <span
      className={`inline-flex items-center justify-center rounded border px-2 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider ${style.bg}`}
    >
      {style.label}
    </span>
  )
}

function CountChip({
  count,
  severity,
}: {
  count: number
  severity: CveSeverity
}) {
  if (count <= 0) return null
  const style = SEVERITY_STYLES[severity]
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[10px] font-mono font-semibold uppercase tracking-wider ${style.bg}`}
    >
      {count} {style.label}
    </span>
  )
}

/* ---------- CVE row with expandable remediation (same pattern as AlertsPage) ---------- */

function CveRow({ finding }: { finding: CveFindingData }) {
  return (
    <Collapsible>
      <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-xl p-4 hover:border-white/10 transition-colors">
        <div className="flex items-center gap-4">
          <SeverityBadge severity={finding.severity} />

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <p className="text-sm font-mono text-white truncate">
                {finding.cve_id}
              </p>
              {finding.cvss_score != null && (
                <span className="text-[11px] text-gray-500">
                  CVSS {finding.cvss_score.toFixed(1)}
                </span>
              )}
            </div>
            <p className="text-xs text-gray-400 mt-1 line-clamp-2">
              {finding.description}
            </p>
          </div>

          <a
            href={finding.nvd_url}
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-medium text-gray-400 hover:text-[#00C853] hover:bg-[#00C853]/5 transition-colors"
            onClick={(e) => e.stopPropagation()}
          >
            NVD <ExternalLink className="size-3.5" />
          </a>

          <CollapsibleTrigger asChild>
            <button
              type="button"
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-gray-400 hover:text-[#00C853] hover:bg-[#00C853]/5 transition-colors group"
            >
              <span>Recomendação</span>
              <ChevronDown className="size-3.5 transition-transform group-data-[state=open]:rotate-180" />
            </button>
          </CollapsibleTrigger>
        </div>

        <CollapsibleContent>
          <div className="mt-3 bg-[#00C853]/5 rounded-lg p-4 border border-[#00C853]/10">
            <p className="text-xs font-semibold text-[#00C853] mb-1">
              Como corrigir
            </p>
            <p className="text-sm text-gray-300 leading-relaxed">
              {finding.remediation}
            </p>
            {finding.fixed_version && (
              <p className="text-xs text-gray-400 mt-2">
                Versão corrigida: {finding.fixed_version}
              </p>
            )}
          </div>
        </CollapsibleContent>
      </div>
    </Collapsible>
  )
}

/* ---------- Group card (one per detected technology) ---------- */

function TechnologyGroupCard({ group }: { group: TechnologyCveGroup }) {
  const [open, setOpen] = useState(true)

  return (
    <Collapsible open={open} onOpenChange={setOpen}>
      <div className="rounded-xl border border-[rgba(140,160,220,0.07)] bg-[#0c1228] overflow-hidden">
        <CollapsibleTrigger asChild>
          <button
            type="button"
            className="w-full flex items-center justify-between gap-3 p-4 hover:bg-white/[0.02] transition-colors"
          >
            <div className="flex items-center gap-3">
              <ChevronDown
                className={`size-4 text-gray-500 transition-transform ${
                  open ? "" : "-rotate-90"
                }`}
              />
              <span className="font-heading font-semibold text-white text-base">
                {group.technology_name}
              </span>
              <span className="text-xs text-gray-500">
                {group.findings.length}{" "}
                {group.findings.length === 1 ? "vulnerabilidade" : "vulnerabilidades"}
              </span>
            </div>
            <div className="flex items-center gap-2 flex-wrap justify-end">
              <CountChip count={group.critical_count} severity="CRITICAL" />
              <CountChip count={group.high_count} severity="HIGH" />
              <CountChip count={group.medium_count} severity="MEDIUM" />
              <CountChip count={group.low_count} severity="LOW" />
            </div>
          </button>
        </CollapsibleTrigger>
        <CollapsibleContent>
          <div className="border-t border-white/5 p-4 flex flex-col gap-3">
            {group.findings.map((finding) => (
              <CveRow key={finding.id} finding={finding} />
            ))}
          </div>
        </CollapsibleContent>
      </div>
    </Collapsible>
  )
}

/* ---------- Top-level page ---------- */

export function Vulnerabilities() {
  const [severity, setSeverity] = useState<"all" | CveSeverity>("all")
  const [technologyId, setTechnologyId] = useState<string>("all")

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["client-cves", severity, technologyId],
    queryFn: () =>
      getClientCves({
        severity: severity === "all" ? undefined : severity,
        technology_id: technologyId === "all" ? undefined : Number(technologyId),
      }),
  })

  // Collect distinct technologies for the dropdown (never filtered by active filter,
  // so the user can always switch between techs without losing the list).
  const technologyOptions = useMemo(() => {
    if (!data?.groups) return [] as { id: number; name: string }[]
    return data.groups.map((g) => ({ id: g.technology_id, name: g.technology_name }))
  }, [data?.groups])

  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <div className="flex size-10 items-center justify-center rounded-lg bg-[#00C853]/10 text-[#00C853]">
            <ShieldAlert className="size-5" />
          </div>
          <div>
            <h1 className="text-2xl font-heading font-bold text-white">
              Vulnerabilidades
            </h1>
            <p className="text-sm text-gray-500">
              CVEs detectadas nas tecnologias do seu ambiente.
            </p>
          </div>
        </div>
        {data && (
          <div className="text-sm text-gray-400">
            {data.total}{" "}
            {data.total === 1 ? "CVE encontrada" : "CVEs encontradas"}
          </div>
        )}
      </div>

      {/* Indicator banner */}
      {data?.indicator && (
        <div
          className={`rounded-xl border px-4 py-3 text-sm ${
            data.indicator.status === "crit"
              ? "border-red-500/20 bg-red-500/5 text-red-300"
              : data.indicator.status === "warn"
              ? "border-amber-500/20 bg-amber-500/5 text-amber-300"
              : "border-[#00C853]/20 bg-[#00C853]/5 text-[#00C853]"
          }`}
        >
          {data.indicator.label}
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-col sm:flex-row sm:flex-wrap gap-3">
        <Select
          value={severity}
          onValueChange={(v) => setSeverity(v as "all" | CveSeverity)}
        >
          <SelectTrigger className="w-full sm:w-48 bg-[#0D1117] border-white/10 text-white">
            <SelectValue placeholder="Severidade" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todas severidades</SelectItem>
            <SelectItem value="CRITICAL">Crítico</SelectItem>
            <SelectItem value="HIGH">Alto</SelectItem>
            <SelectItem value="MEDIUM">Médio</SelectItem>
            <SelectItem value="LOW">Baixo</SelectItem>
          </SelectContent>
        </Select>

        <Select value={technologyId} onValueChange={setTechnologyId}>
          <SelectTrigger className="w-full sm:w-64 bg-[#0D1117] border-white/10 text-white">
            <SelectValue placeholder="Tecnologia" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Todas tecnologias</SelectItem>
            {technologyOptions.map((t) => (
              <SelectItem key={t.id} value={String(t.id)}>
                {t.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Loading */}
      {isLoading && (
        <div className="flex flex-col gap-3">
          <Skeleton className="h-24 w-full rounded-xl" />
          <Skeleton className="h-24 w-full rounded-xl" />
          <Skeleton className="h-24 w-full rounded-xl" />
        </div>
      )}

      {/* Error */}
      {isError && (
        <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-300">
          Não foi possível carregar as vulnerabilidades.
          {error instanceof Error ? ` (${error.message})` : ""}
        </div>
      )}

      {/* Empty state */}
      {!isLoading && !isError && data && data.groups.length === 0 && (
        <div className="rounded-xl border border-[rgba(140,160,220,0.07)] bg-[#0c1228] p-10 text-center">
          <ShieldCheck className="mx-auto size-12 text-[#00C853] mb-3" />
          <p className="text-white font-heading text-lg mb-1">
            Nenhuma vulnerabilidade encontrada
          </p>
          <p className="text-sm text-gray-400">
            Seu ambiente está limpo. O scanner CVE roda semanalmente e novas
            descobertas aparecerão aqui automaticamente.
          </p>
        </div>
      )}

      {/* Groups */}
      {!isLoading && !isError && data && data.groups.length > 0 && (
        <div className="flex flex-col gap-4">
          {data.groups.map((group) => (
            <TechnologyGroupCard key={group.technology_id} group={group} />
          ))}
        </div>
      )}
    </div>
  )
}
