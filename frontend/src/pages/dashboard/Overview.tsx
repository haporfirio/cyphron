import {
  BrainCircuit,
  Server,
  Lock,
  Globe,
  Shield,
} from "lucide-react";

/* ---------- Score Gauge ---------- */
const SCORE = 98;
const RADIUS = 54;
const STROKE = 8;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
const OFFSET = CIRCUMFERENCE - (SCORE / 100) * CIRCUMFERENCE;

function ScoreGauge() {
  return (
    <div className="bg-[#0B1221] border border-white/5 rounded-2xl p-6 flex flex-col items-center justify-center">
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
            stroke="#10B981"
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={CIRCUMFERENCE}
            strokeDashoffset={OFFSET}
            className="transition-all duration-1000"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-4xl font-bold text-white">{SCORE}</span>
          <span className="text-xs text-gray-400">/100</span>
        </div>
      </div>
      <p className="text-sm font-medium text-white">Score de Seguran&ccedil;a</p>
      <p className="text-xs text-emerald-400 mt-1">Excelente</p>
    </div>
  );
}

/* ---------- AI Summary ---------- */
function AISummary() {
  return (
    <div className="bg-gradient-to-br from-[#0B1221] to-[#0A1024] border border-[#0066FF]/20 rounded-2xl p-6 flex flex-col">
      <div className="flex items-center gap-3 mb-4">
        <div className="size-10 rounded-xl bg-[#0066FF]/10 flex items-center justify-center">
          <BrainCircuit className="size-5 text-[#0066FF]" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-white">
            Resumo di{"á"}rio da IA
          </h2>
          <p className="text-xs text-gray-500">Gerado hoje {"à"}s 06:00 UTC</p>
        </div>
      </div>
      <p className="text-sm text-gray-400 leading-relaxed">
        Sua infraestrutura operou sem interrup{"çõ"}es nas {"ú"}ltimas 24h. O
        certificado SSL do dom{"í"}nio principal foi renovado com sucesso ontem.
        Nenhuma vulnerabilidade cr{"í"}tica (CVE) foi identificada no {"ú"}ltimo
        scan semanal. Recomendamos verificar a expira{"çã"}o do dom{"í"}nio,
        que vence em 42 dias.
      </p>
    </div>
  );
}

/* ---------- Monitor Card ---------- */
interface MonitorCardProps {
  icon: React.ElementType;
  title: string;
  value: string;
  detail: string;
  status: "ok" | "warning";
}

function MonitorCard({ icon: Icon, title, value, detail, status }: MonitorCardProps) {
  return (
    <div className="bg-[#0B1221] border border-white/5 rounded-2xl p-5 hover:border-white/10 transition-colors">
      <div className="flex items-center justify-between mb-3">
        <Icon className="size-5 text-gray-400" />
        <span
          className={`text-xs font-medium px-2 py-0.5 rounded-full ${
            status === "ok"
              ? "bg-emerald-500/10 text-emerald-400"
              : "bg-[#F59E0B]/10 text-[#F59E0B]"
          }`}
        >
          {status === "ok" ? "OK" : "Aten\u00e7\u00e3o"}
        </span>
      </div>
      <p className="text-2xl font-bold text-white mb-1">{value}</p>
      <p className="text-xs text-gray-500">{title}</p>
      <p className="text-xs text-gray-500 mt-0.5">{detail}</p>
    </div>
  );
}

/* ---------- Alerts Table ---------- */
const alerts = [
  {
    severity: "critical" as const,
    event: "Tentativa de acesso n\u00e3o autorizado detectada",
    date: "06 Abr 2026, 09:14",
  },
  {
    severity: "info" as const,
    event: "Certificado SSL renovado automaticamente",
    date: "05 Abr 2026, 22:00",
  },
  {
    severity: "info" as const,
    event: "Scan de vulnerabilidades conclu\u00eddo sem alertas",
    date: "05 Abr 2026, 18:30",
  },
];

function severityBadge(level: "critical" | "info") {
  if (level === "critical") {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-500/20 text-red-400">
        Cr{"í"}tico
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-500/20 text-gray-400">
      Info
    </span>
  );
}

/* ---------- Overview Page ---------- */
export function Overview() {
  return (
    <div className="space-y-8">
      {/* Placeholder banner */}
      <div className="rounded-lg border border-[#F59E0B]/30 bg-[#F59E0B]/5 px-4 py-3">
        <p className="text-sm text-[#F59E0B]">
          Os dados abaixo s{"ã"}o ilustrativos. A integra{"çã"}o com dados reais
          ser{"á"} ativada em breve.
        </p>
      </div>

      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Vis{"ã"}o Geral</h1>
        <p className="text-sm text-gray-400 mt-1">
          Bem-vindo de volta. Sua infraestrutura est{"á"} segura hoje.
        </p>
      </div>

      {/* Score + AI Summary */}
      <div className="grid grid-cols-3 gap-6">
        <ScoreGauge />
        <div className="col-span-2">
          <AISummary />
        </div>
      </div>

      {/* Monitoring Grid */}
      <div className="grid grid-cols-4 gap-4">
        <MonitorCard
          icon={Server}
          title="Uptime"
          value="100%"
          detail={"\u00daltimo check: 1m atr\u00e1s"}
          status="ok"
        />
        <MonitorCard
          icon={Lock}
          title="SSL"
          value="V\u00e1lido"
          detail="Expira em 214 dias"
          status="ok"
        />
        <MonitorCard
          icon={Globe}
          title="Dom\u00ednio"
          value="Registrado"
          detail="Expira em 42 dias"
          status="warning"
        />
        <MonitorCard
          icon={Shield}
          title="DNSBL"
          value="Limpo"
          detail="Nenhuma blacklist"
          status="ok"
        />
      </div>

      {/* Recent Alerts Table */}
      <div className="bg-[#0B1221] border border-white/5 rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-white/5">
          <h2 className="text-base font-semibold text-white">
            Alertas Recentes
          </h2>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-white/5 text-xs text-gray-500 uppercase tracking-wider">
              <th className="text-left px-6 py-3 font-medium">Severidade</th>
              <th className="text-left px-6 py-3 font-medium">Evento</th>
              <th className="text-left px-6 py-3 font-medium">Data</th>
            </tr>
          </thead>
          <tbody>
            {alerts.map((alert, i) => (
              <tr
                key={i}
                className="border-b border-white/5 last:border-0 hover:bg-white/[0.02] transition-colors"
              >
                <td className="px-6 py-4">{severityBadge(alert.severity)}</td>
                <td className="px-6 py-4 text-sm text-gray-300">
                  {alert.event}
                </td>
                <td className="px-6 py-4 text-sm text-gray-500">
                  {alert.date}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
