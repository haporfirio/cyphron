import { Shield } from "lucide-react";
import type { DashboardClient } from "@/types";

const LEVEL_COLORS: Record<string, string> = {
  critical: "#f03c3c",
  low: "#f5a31a",
  medium: "#f5a31a",
  high: "#1dc87a",
  excellent: "#4d70ff",
};

const LEVEL_LABELS: Record<string, string> = {
  critical: "Critico",
  low: "Baixo",
  medium: "Medio",
  high: "Alto",
  excellent: "Excelente",
};

const CATEGORY_LABELS: Record<string, string> = {
  cve: "Vulnerabilidades (CVE)",
  logs: "Analise de Logs",
  uptime: "Disponibilidade",
  ssl_domain: "SSL e Dominio",
  blacklist: "Blacklist",
};

function getCategoryBarColor(score: number): string {
  if (score >= 90) return "#1dc87a";
  if (score >= 70) return "#4d70ff";
  if (score >= 50) return "#f5a31a";
  return "#f03c3c";
}

function formatTimestamp(iso: string): string {
  const d = new Date(iso);
  const day = String(d.getDate()).padStart(2, "0");
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const year = d.getFullYear();
  const hours = String(d.getHours()).padStart(2, "0");
  const minutes = String(d.getMinutes()).padStart(2, "0");
  return `${day}/${month}/${year} ${hours}:${minutes}`;
}

interface SecurityScoreCardProps {
  score: DashboardClient["security_score"];
}

export function SecurityScoreCard({ score }: SecurityScoreCardProps) {
  if (!score) {
    return (
      <div className="rounded-lg p-4" style={{ background: "#090d1f", border: "1px solid rgba(140,160,220,0.07)" }}>
        <p className="text-sm text-[#6a8099]">
          Score de segurança ainda não calculado
        </p>
      </div>
    );
  }

  const levelColor = LEVEL_COLORS[score.level] ?? "#6a8099";
  const levelLabel = LEVEL_LABELS[score.level] ?? score.level;
  const categories = Object.entries(score.categories);

  return (
    <div className="rounded-lg p-4" style={{ background: "#090d1f", border: "1px solid rgba(140,160,220,0.07)" }}>
      {/* Header */}
      <div className="mb-4 flex items-center gap-2">
        <Shield className="size-4 text-[#8fa3b8]" />
        <h4 className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
          Score de Seguranca
        </h4>
      </div>

      {/* Score and Level */}
      <div className="mb-4">
        <span
          className="text-3xl font-bold"
          style={{ color: levelColor }}
        >
          {score.total}
        </span>
        <span
          className="ml-2 text-sm font-medium"
          style={{ color: levelColor }}
        >
          {levelLabel}
        </span>
      </div>

      {/* Category Breakdown */}
      {categories.length > 0 && (
        <div className="mb-4 space-y-2">
          {categories.map(([key, cat]) => {
            const barColor = getCategoryBarColor(cat.score);
            const label = CATEGORY_LABELS[key] ?? cat.name;
            return (
              <div key={key}>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-[#8fa3b8]">{label}</span>
                  <span className="font-mono font-bold" style={{ color: barColor, fontFamily: "'Fira Code', monospace" }}>{cat.score}</span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full" style={{ background: "rgba(140,160,220,0.08)" }}>
                  <div
                    className="h-full rounded-full transition-all duration-300"
                    style={{
                      width: `${Math.min(100, Math.max(0, cat.score))}%`,
                      backgroundColor: barColor,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Penalties */}
      {score.penalties.length > 0 && (
        <div className="mb-4">
          <p className="mb-1 text-xs text-[#8fa3b8]">Penalidades</p>
          <ul className="space-y-0.5">
            {score.penalties.map((penalty, i) => (
              <li key={i} className="text-xs text-[#f5a31a]">
                {typeof penalty === "string"
                  ? penalty
                  : `${penalty.reason} (-${penalty.points}pts)`}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Timestamp */}
      <p className="text-xs text-[#6a8099]">
        Calculado em {formatTimestamp(score.calculated_at)}
      </p>
    </div>
  );
}
