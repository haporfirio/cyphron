import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { getClientOverview } from "@/api/client-dashboard";
import { GuidedTour } from "@/components/onboarding/GuidedTour";
import { Skeleton } from "@/components/ui/skeleton";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { format, formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale/pt-BR";
import {
  BrainCircuit,
  Server,
  Lock,
  Globe,
  Shield,
  RefreshCw,
} from "lucide-react";
import { CloudflareSection } from "@/components/features/dashboard/CloudflareSection";
import type {
  ClientOverviewResponse,
  MonitorHealthIndicator,
  ClientAlertData,
  ScoreTrendPoint,
} from "@/types";

/* ---------- Constants ---------- */
const RADIUS = 54;
const STROKE = 8;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

const MONITOR_META: Record<
  string,
  { icon: React.ElementType; title: string }
> = {
  uptime: { icon: Server, title: "Uptime" },
  ssl: { icon: Lock, title: "SSL" },
  domain: { icon: Globe, title: "Dom\u00ednio" },
  blacklist: { icon: Shield, title: "DNSBL" },
};

/** Contextual subtitle for each monitor card -- disambiguates big number.
 * Replaces the duplicated `indicator.label` subtitle with type-specific context
 * (response time for uptime, issuer/registrar and expiry date for SSL/domain,
 * lists-checked count for blacklist). */
function getMonitorSubtitle(
  key: string,
  indicator: MonitorHealthIndicator,
): string | null {
  if (indicator.status === "pending") return null;
  const details = (indicator.details ?? {}) as Record<string, unknown>;

  if (key === "uptime") {
    const ms = Number(details.avg_response_ms ?? 0);
    if (!ms) return null;
    return `Tempo m\u00e9dio ${Math.round(ms)}ms`;
  }

  if (key === "ssl" || key === "domain") {
    const expiry = details.expiry_date as string | undefined;
    const contextKey = key === "ssl" ? "issuer" : "registrar";
    const context = details[contextKey] as string | undefined;
    if (expiry) {
      try {
        const date = new Date(expiry);
        const formatted = date.toLocaleDateString("pt-BR");
        return context
          ? `${context} \u00b7 Expira em ${formatted}`
          : `Expira em ${formatted}`;
      } catch {
        /* fall through */
      }
    }
    return context ?? null;
  }

  if (key === "blacklist") {
    const listed = Number(details.listed_count ?? 0);
    const checked = Number(details.lists_checked ?? 0);
    if (listed > 0) {
      return `${listed} listas apontando o dom\u00ednio`;
    }
    if (checked > 0) {
      return `${checked} listas verificadas`;
    }
    return null;
  }

  return null;
}

const STATUS_MAP: Record<
  string,
  { text: string; className: string }
> = {
  ok: { text: "OK", className: "bg-emerald-500/10 text-emerald-400" },
  warn: { text: "Aten\u00e7\u00e3o", className: "bg-[#F59E0B]/10 text-[#F59E0B]" },
  crit: { text: "Cr\u00edtico", className: "bg-red-500/10 text-red-400" },
  pending: { text: "Pendente", className: "bg-gray-500/10 text-gray-400" },
};

const SEVERITY_MAP: Record<
  string,
  { text: string; className: string }
> = {
  critical: { text: "Cr\u00edtico", className: "bg-red-500/20 text-red-400" },
  high: { text: "Alto", className: "bg-orange-500/20 text-orange-400" },
  medium: { text: "M\u00e9dio", className: "bg-[#F59E0B]/20 text-[#F59E0B]" },
  low: { text: "Baixo", className: "bg-emerald-500/20 text-emerald-400" },
  info: { text: "Info", className: "bg-gray-500/20 text-gray-400" },
};

/* ---------- Score Gauge ---------- */
function ScoreGauge({
  score,
  qualityLabel,
}: {
  score: number;
  qualityLabel: string;
}) {
  const offset = CIRCUMFERENCE - (score / 100) * CIRCUMFERENCE;
  const strokeColor =
    score >= 80 ? "#10B981" : score >= 50 ? "#F59E0B" : "#EF4444";
  const labelColor =
    score >= 80
      ? "text-emerald-400"
      : score >= 50
        ? "text-[#F59E0B]"
        : "text-red-400";

  return (
    <div className="flex flex-col items-center justify-center">
      <div className="relative size-40 mb-4">
        <svg viewBox="0 0 128 128" className="size-full -rotate-90">
          <circle
            cx="64"
            cy="64"
            r={RADIUS}
            fill="none"
            stroke="rgba(255,255,255,0.05)"
            strokeWidth={STROKE}
          />
          <circle
            cx="64"
            cy="64"
            r={RADIUS}
            fill="none"
            stroke={strokeColor}
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={CIRCUMFERENCE}
            strokeDashoffset={offset}
            className="transition-all duration-1000"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-4xl font-bold text-white">{score}</span>
          <span className="text-xs text-gray-400">/100</span>
        </div>
      </div>
      <p className="text-sm font-medium text-white">Score de Seguran&ccedil;a</p>
      <p className={`text-xs mt-1 ${labelColor}`}>{qualityLabel}</p>
    </div>
  );
}

function ScoreGaugeSkeleton() {
  return (
    <div className="flex flex-col items-center justify-center">
      <Skeleton className="size-40 rounded-full mb-4" />
      <Skeleton className="h-4 w-32 mb-1" />
      <Skeleton className="h-3 w-20" />
    </div>
  );
}

/* ---------- Score Trend Chart ---------- */
function ScoreTrendChart({ data }: { data: ScoreTrendPoint[] }) {
  if (data.length < 2) {
    return (
      <div className="flex items-center justify-center h-24 text-xs text-gray-500">
        Dados insuficientes para gerar o gr&aacute;fico de tend&ecirc;ncia
      </div>
    );
  }

  return (
    <div className="h-24 mt-4">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="scoreGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#84FF00" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#84FF00" stopOpacity={0} />
            </linearGradient>
          </defs>
          <XAxis
            dataKey="date"
            hide
          />
          <YAxis domain={[0, 100]} hide />
          <Tooltip
            contentStyle={{
              backgroundColor: "#0D1117",
              border: "1px solid rgba(255,255,255,0.1)",
              borderRadius: "8px",
              color: "#fff",
              fontSize: "12px",
            }}
            labelStyle={{ color: "#9CA3AF" }}
            formatter={(value) => [`${value}/100`, "Score"] as [string, string]}
          />
          <Area
            type="monotone"
            dataKey="score"
            stroke="#84FF00"
            strokeWidth={2}
            fill="url(#scoreGradient)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

/* ---------- AI Summary ---------- */
function AISummaryCard({
  content,
  generatedAt,
}: {
  content: string;
  generatedAt: string;
}) {
  const dateFormatted = format(new Date(generatedAt), "dd/MM/yyyy 'às' HH:mm", {
    locale: ptBR,
  });

  return (
    <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-6 flex flex-col h-full">
      <div className="flex items-center gap-3 mb-4">
        <div className="size-10 rounded-xl bg-[#84FF00]/10 flex items-center justify-center">
          <BrainCircuit className="size-5 text-[#84FF00]" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-white">
            Resumo di&aacute;rio da IA
          </h2>
          <p className="text-xs text-gray-500">{dateFormatted}</p>
        </div>
      </div>
      <div className="text-sm text-gray-400 leading-relaxed space-y-3 overflow-y-auto max-h-[320px] pr-1">
        {content.split(/(?=Vis[aã]o Geral:|Eventos Cr[ií]ticos:|Tend[eê]ncias:|Recomenda[cç][oõ]es:)/).filter(Boolean).map((section, i) => {
          const match = section.match(/^([^:]+:)\s*/);
          if (match) {
            return (
              <div key={i}>
                <p className="text-xs font-semibold text-[#84FF00] uppercase tracking-wide mb-1">{match[1]}</p>
                <p>{section.slice(match[0].length)}</p>
              </div>
            );
          }
          return <p key={i}>{section}</p>;
        })}
      </div>
    </div>
  );
}

function AISummaryEmpty() {
  return (
    <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-6 flex flex-col h-full">
      <div className="flex items-center gap-3 mb-4">
        <div className="size-10 rounded-xl bg-[#84FF00]/10 flex items-center justify-center">
          <BrainCircuit className="size-5 text-[#84FF00]" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-white">
            Resumo di&aacute;rio da IA
          </h2>
        </div>
      </div>
      <p className="text-sm text-gray-500 leading-relaxed">
        Resumos di&aacute;rios da IA ser&atilde;o gerados ap&oacute;s o primeiro ciclo de
        monitoramento do seu dom&iacute;nio.
      </p>
    </div>
  );
}

function AISummarySkeleton() {
  return (
    <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-6 flex flex-col h-full">
      <div className="flex items-center gap-3 mb-4">
        <Skeleton className="size-10 rounded-xl" />
        <div>
          <Skeleton className="h-5 w-40 mb-1" />
          <Skeleton className="h-3 w-24" />
        </div>
      </div>
      <Skeleton className="h-4 w-full mb-2" />
      <Skeleton className="h-4 w-full mb-2" />
      <Skeleton className="h-4 w-3/4" />
    </div>
  );
}

/* ---------- Monitor Card ---------- */
function MonitorCard({
  icon: Icon,
  title,
  indicator,
  subtitle,
}: {
  icon: React.ElementType;
  title: string;
  indicator: MonitorHealthIndicator;
  subtitle?: string | null;
}) {
  const statusInfo = STATUS_MAP[indicator.status] || STATUS_MAP.pending;

  return (
    <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-5 hover:border-white/10 transition-colors">
      <div className="flex items-center justify-between mb-3">
        <Icon className="size-5 text-gray-400" />
        <span
          className={`text-xs font-medium px-2 py-0.5 rounded-full ${statusInfo.className}`}
        >
          {statusInfo.text}
        </span>
      </div>
      <p className="text-2xl font-bold text-white mb-1">
        {indicator.value || indicator.label}
      </p>
      <p className="text-xs text-gray-500">{title}</p>
      {subtitle && (
        <p className="text-xs text-gray-500 mt-0.5">{subtitle}</p>
      )}
    </div>
  );
}

function MonitorCardSkeleton() {
  return (
    <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-5">
      <div className="flex items-center justify-between mb-3">
        <Skeleton className="size-5 rounded" />
        <Skeleton className="h-5 w-12 rounded-full" />
      </div>
      <Skeleton className="h-8 w-20 mb-1" />
      <Skeleton className="h-3 w-16" />
    </div>
  );
}

/* ---------- Severity Badge ---------- */
function SeverityBadge({ severity }: { severity: string }) {
  const info = SEVERITY_MAP[severity] || SEVERITY_MAP.info;
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${info.className}`}
    >
      {info.text}
    </span>
  );
}

/* ---------- Alerts Table ---------- */
function AlertsTable({ alerts }: { alerts: ClientAlertData[] }) {
  if (alerts.length === 0) {
    return (
      <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-8 text-center">
        <p className="text-sm font-medium text-white mb-1">
          Nenhum alerta ativo
        </p>
        <p className="text-xs text-gray-500">
          Sua infraestrutura est&aacute; operando normalmente.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl overflow-hidden">
      <div className="px-4 sm:px-6 py-4 border-b border-white/5">
        <h2 className="text-base font-semibold text-white">
          Alertas Recentes
        </h2>
      </div>

      {/* Mobile: card list */}
      <ul className="sm:hidden divide-y divide-white/5">
        {alerts.map((alert) => (
          <li key={alert.id} className="px-4 py-3">
            <div className="flex items-center justify-between gap-3 mb-1.5">
              <SeverityBadge severity={alert.severity} />
              <span className="text-[11px] text-gray-500 whitespace-nowrap">
                {formatDistanceToNow(new Date(alert.created_at), {
                  addSuffix: true,
                  locale: ptBR,
                })}
              </span>
            </div>
            <p className="text-sm text-gray-200 leading-snug">{alert.title}</p>
          </li>
        ))}
      </ul>

      {/* Desktop: table */}
      <div className="hidden sm:block">
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/5 text-xs text-gray-500 uppercase tracking-wider">
              <th className="text-left px-6 py-3 font-medium">Severidade</th>
              <th className="text-left px-6 py-3 font-medium">Evento</th>
              <th className="text-left px-6 py-3 font-medium">Data</th>
            </tr>
          </thead>
          <tbody>
            {alerts.map((alert) => (
              <tr
                key={alert.id}
                className="border-b border-white/5 last:border-0 hover:bg-white/[0.02] transition-colors"
              >
                <td className="px-6 py-4">
                  <SeverityBadge severity={alert.severity} />
                </td>
                <td className="px-6 py-4 text-sm text-gray-300">
                  {alert.title}
                </td>
                <td className="px-6 py-4 text-sm text-gray-500">
                  {formatDistanceToNow(new Date(alert.created_at), {
                    addSuffix: true,
                    locale: ptBR,
                  })}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function AlertsTableSkeleton() {
  return (
    <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl overflow-hidden">
      <div className="px-6 py-4 border-b border-white/5">
        <Skeleton className="h-5 w-32" />
      </div>
      <div className="p-6 space-y-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="flex items-center gap-4">
            <Skeleton className="h-6 w-16 rounded-full" />
            <Skeleton className="h-4 flex-1" />
            <Skeleton className="h-4 w-24" />
          </div>
        ))}
      </div>
    </div>
  );
}

/* ---------- Error State ---------- */
function ErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 space-y-4">
      <p className="text-sm text-gray-400 text-center max-w-md">
        N&atilde;o foi poss&iacute;vel carregar os dados. Verifique sua
        conex&atilde;o e tente novamente.
      </p>
      <button
        onClick={onRetry}
        className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[#84FF00] text-white text-sm font-medium hover:bg-[#0055DD] transition-colors"
      >
        <RefreshCw className="size-4" />
        Tentar novamente
      </button>
    </div>
  );
}

/* ---------- Loading State ---------- */
function OverviewSkeleton() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <Skeleton className="h-8 w-48 mb-2" />
        <Skeleton className="h-4 w-72" />
      </div>

      {/* Score + AI Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 lg:gap-6">
        <div className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-6">
          <ScoreGaugeSkeleton />
        </div>
        <div className="lg:col-span-2">
          <AISummarySkeleton />
        </div>
      </div>

      {/* Monitor Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 lg:gap-4">
        {[1, 2, 3, 4].map((i) => (
          <MonitorCardSkeleton key={i} />
        ))}
      </div>

      {/* Alerts */}
      <AlertsTableSkeleton />
    </div>
  );
}

/* ---------- Overview Content ---------- */
function OverviewContent({ data }: { data: ClientOverviewResponse }) {
  const score = data.security_score;
  const monitorKeys = Object.keys(MONITOR_META);

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Vis&atilde;o Geral</h1>
        <p className="text-sm text-gray-400 mt-1">{data.greeting}</p>
      </div>

      {/* Score + AI Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 lg:gap-6">
        <div data-tour="score" className="bg-[#0c1228] border border-[rgba(140,160,220,0.07)] rounded-2xl p-6">
          {score ? (
            <>
              <ScoreGauge
                score={score.overall_score}
                qualityLabel={score.quality_label}
              />
              <ScoreTrendChart data={data.score_trend} />
            </>
          ) : (
            <div className="flex flex-col items-center justify-center py-8">
              <p className="text-sm text-gray-500">Score ainda n&atilde;o calculado</p>
            </div>
          )}
        </div>
        <div data-tour="ai-summary" className="lg:col-span-2">
          {data.ai_summary ? (
            <AISummaryCard
              content={data.ai_summary.content}
              generatedAt={data.ai_summary.generated_at}
            />
          ) : (
            <AISummaryEmpty />
          )}
        </div>
      </div>

      {/* Monitor Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 lg:gap-4">
        {monitorKeys.map((key) => {
          const meta = MONITOR_META[key];
          const indicator = data.health_status[key];
          if (!indicator) return null;
          return (
            <MonitorCard
              key={key}
              icon={meta.icon}
              title={meta.title}
              indicator={indicator}
              subtitle={getMonitorSubtitle(key, indicator)}
            />
          );
        })}
      </div>

      {/* Cloudflare (opt-in per-client via admin) */}
      {data.cloudflare_data && (
        <CloudflareSection cfData={data.cloudflare_data} />
      )}

      {/* Alerts */}
      <div data-tour="alerts">
        <AlertsTable alerts={data.recent_alerts} />
      </div>
    </div>
  );
}

/* ---------- Overview Page ---------- */
export function Overview() {
  const [showTour, setShowTour] = useState(false);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["client-overview"],
    queryFn: getClientOverview,
    staleTime: 5 * 60 * 1000, // 5 min per UI-SPEC
    refetchOnWindowFocus: true,
  });

  // Start guided tour on first visit (after dashboard renders)
  useEffect(() => {
    const tourCompleted = localStorage.getItem("cyphron_tour_completed");
    if (!tourCompleted && data) {
      const timer = setTimeout(() => setShowTour(true), 500);
      return () => clearTimeout(timer);
    }
  }, [data]);

  function handleTourFinish() {
    localStorage.setItem("cyphron_tour_completed", "true");
    setShowTour(false);
  }

  if (isLoading) return <OverviewSkeleton />;
  if (error) return <ErrorState onRetry={() => refetch()} />;
  if (!data) return <ErrorState onRetry={() => refetch()} />;

  return (
    <>
      <GuidedTour run={showTour} onFinish={handleTourFinish} />
      <OverviewContent data={data} />
    </>
  );
}
