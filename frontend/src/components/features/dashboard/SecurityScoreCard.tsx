import { Shield } from "lucide-react";
import type { DashboardClient } from "@/types";

const LEVEL_COLORS: Record<string, string> = {
  critical: "#E24B4A",
  low: "#EF9F27",
  medium: "#EF9F27",
  high: "#5DCAA5",
  excellent: "#0066FF",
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
  if (score >= 90) return "#5DCAA5";
  if (score >= 70) return "#0066FF";
  if (score >= 50) return "#EF9F27";
  return "#E24B4A";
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
      <div className="rounded-lg border border-[#1a2844] bg-[#0D1630] p-4">
        <p className="text-sm text-[#4a5a6d]">
          Score de seguranca ainda nao calculado
        </p>
      </div>
    );
  }

  const levelColor = LEVEL_COLORS[score.level] ?? "#4a5a6d";
  const levelLabel = LEVEL_LABELS[score.level] ?? score.level;
  const categories = Object.entries(score.categories);

  return (
    <div className="rounded-lg border border-[#1a2844] bg-[#0D1630] p-4">
      {/* Header */}
      <div className="mb-4 flex items-center gap-2">
        <Shield className="size-4 text-[#6b7a8d]" />
        <h4 className="text-xs font-normal uppercase tracking-[0.05em] text-[#6b7a8d]">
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
                  <span className="text-[#6b7a8d]">{label}</span>
                  <span className="text-white">{cat.score}</span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#1a2844]">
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
          <p className="mb-1 text-xs text-[#6b7a8d]">Penalidades</p>
          <ul className="space-y-0.5">
            {score.penalties.map((penalty, i) => (
              <li key={i} className="text-xs text-[#EF9F27]">
                {penalty}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Timestamp */}
      <p className="text-xs text-[#4a5a6d]">
        Calculado em {formatTimestamp(score.calculated_at)}
      </p>
    </div>
  );
}
