import { ShieldCheck, AlertTriangle } from "lucide-react";
import type { DashboardClient } from "@/types";

const LEVEL_COLORS: Record<string, string> = {
  critical: "var(--color-status-crit)",
  attention: "var(--color-status-warn)",
  good: "var(--color-status-ok)",
  excellent: "var(--color-accent)",
};
const LEVEL_LABELS: Record<string, string> = { critical: "Crítico", attention: "Atenção", good: "Bom", excellent: "Excelente" };
const CATEGORY_LABELS: Record<string, string> = { cve: "Vulnerabilidades", logs: "Anomalias (Logs)", uptime: "Disponibilidade", ssl_domain: "Infra (SSL/DNS)", blacklist: "Reputação (IP)" };

function getCategoryBarColor(score: number): string {
  if (score >= 90) return "var(--color-status-ok)";
  if (score >= 70) return "var(--color-accent)";
  if (score >= 50) return "var(--color-status-warn)";
  return "var(--color-status-crit)";
}

export function SecurityScoreCard({ score }: { score: DashboardClient["security_score"] }) {
  if (!score) return null;

  const levelColor = LEVEL_COLORS[score.level] ?? "var(--color-text-muted)";
  const levelLabel = LEVEL_LABELS[score.level] ?? score.level;
  const categories = Object.entries(score.categories);

  return (
    <div className="rounded-xl p-6 bg-bg-card border border-border shadow-sm flex flex-col h-full relative overflow-hidden">
      {/* Efeito Glow de Fundo baseado no status */}
      <div
        className="absolute -top-12 -right-12 w-40 h-40 rounded-full blur-3xl opacity-[0.15] pointer-events-none"
        style={{ backgroundColor: levelColor }}
      ></div>

      <div className="flex items-center gap-2 mb-6">
        <ShieldCheck className="size-4 text-text-secondary" />
        <h4 className="text-xs font-bold uppercase tracking-widest text-text-secondary">Security Score</h4>
      </div>

      <div className="flex items-end gap-3 mb-8">
        <span className="font-heading text-7xl font-black leading-none tracking-tighter" style={{ color: levelColor }}>
          {score.total}
        </span>
        <div className="flex flex-col pb-2">
          <span className="text-[10px] text-text-secondary uppercase tracking-widest font-bold">Status</span>
          <span className="text-xl font-bold" style={{ color: levelColor }}>{levelLabel}</span>
        </div>
      </div>

      {categories.length > 0 && (
        <div className="flex flex-col gap-4 flex-1">
          {categories.map(([key, cat]) => {
            const barColor = getCategoryBarColor(cat.score);
            const label = CATEGORY_LABELS[key] ?? cat.name;
            return (
              <div key={key} className="flex flex-col gap-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-text-secondary font-medium">{label}</span>
                  <span className="font-mono font-bold" style={{ color: barColor }}>{cat.score}/100</span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-bg-primary border border-border/50">
                  <div
                    className="h-full rounded-full transition-all duration-1000 ease-out relative"
                    style={{
                      width: `${Math.min(100, Math.max(0, cat.score))}%`,
                      backgroundColor: barColor,
                      boxShadow: `0 0 10px ${barColor}`,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}

      {score.penalties.length > 0 && (
        <div className="mt-6 pt-4 border-t border-border/50 relative z-10">
          <div className="flex items-center gap-1.5 mb-3 text-status-warn">
            <AlertTriangle className="size-3.5" />
            <span className="text-[10px] uppercase font-bold tracking-wider">Penalidades Ativas</span>
          </div>
          <ul className="space-y-2">
            {score.penalties.map((penalty, i) => (
              <li key={i} className="text-xs flex items-start justify-between bg-bg-primary p-2 rounded-md border border-border/50">
                <span className="text-text-secondary pr-2 leading-tight">
                  {typeof penalty === "string" ? penalty : penalty.reason}
                </span>
                <span className="text-status-crit font-mono font-bold shrink-0 mt-0.5">
                  -{typeof penalty === "string" ? "10" : penalty.points}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
