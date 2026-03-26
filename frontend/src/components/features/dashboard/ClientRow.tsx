import { useState } from "react";
import { ChevronDown, ChevronRight, Shield, AlertTriangle } from "lucide-react";

function FireWallIcon({ color = "#f03c3c", size = 20 }: { color?: string; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none">
      <path d="M2,12 C2,10 1,8 3,6 C4,4 5,5 5,8 C6,10 5.5,11.5 4,12 Z" fill={color} opacity="0.75"/>
      <path d="M8,13 C6,11 5,8 8,5 C9,3 9.5,2 10,1 C10.5,2 11,3 12,5 C15,8 14,11 12,13 Z" fill={color}/>
      <path d="M15,12 C14.5,11 14,8 16,6 C17,5 18,6 17,8 C17.5,10 16.5,11.5 15,12 Z" fill={color} opacity="0.75"/>
      <rect x="1" y="13" width="7.5" height="3" rx="0.4" fill={color} opacity="0.9"/>
      <rect x="10" y="13" width="9" height="3" rx="0.4" fill={color} opacity="0.9"/>
      <rect x="1" y="16.5" width="5" height="2.5" rx="0.4" fill={color} opacity="0.8"/>
      <rect x="7.5" y="16.5" width="5" height="2.5" rx="0.4" fill={color} opacity="0.8"/>
      <rect x="14" y="16.5" width="5" height="2.5" rx="0.4" fill={color} opacity="0.8"/>
    </svg>
  );
}
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import type { DashboardClient } from "@/types";
import { StatusIndicator } from "./StatusIndicator";
import { SecurityScoreBadge } from "./SecurityScoreBadge";
import { ExpandedClientView } from "./ExpandedClientView";

interface ClientRowProps {
  client: DashboardClient;
}

/** Derive worst severity from all health indicators */
function getOverallSeverity(
  health: DashboardClient["health_status"],
): "crit" | "warn" | "ok" {
  const statuses = Object.values(health)
    .filter(Boolean)
    .map((ind) => ind!.status);
  if (statuses.includes("crit")) return "crit";
  if (statuses.includes("warn")) return "warn";
  return "ok";
}

const severityStroke: Record<string, string> = {
  ok: "#1dc87a",
  warn: "#f5a31a",
  crit: "#f03c3c",
};

export function ClientRow({ client }: ClientRowProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  const indicators = Object.entries(client.health_status).filter(
    ([, v]) => v != null,
  ) as [
    string,
    { status: "ok" | "warn" | "crit" | "pending"; label: string },
  ][];

  const severity = getOverallSeverity(client.health_status);
  const strokeColor = severityStroke[severity];

  return (
    <Collapsible open={isExpanded} onOpenChange={setIsExpanded}>
      <div
        className="overflow-hidden border bg-[#0c1228] transition-all duration-150"
        style={{
          borderRadius: "10px",
          borderColor: "rgba(140, 160, 220, 0.07)",
          boxShadow: "0 2px 14px rgba(0, 0, 15, 0.55), 0 0 0 1px rgba(255, 255, 255, 0.032)",
        }}
        onMouseEnter={(e) => {
          (e.currentTarget as HTMLDivElement).style.borderColor = "rgba(140, 160, 220, 0.13)";
          (e.currentTarget as HTMLDivElement).style.boxShadow = "0 4px 24px rgba(0, 0, 15, 0.7), 0 0 0 1px rgba(255, 255, 255, 0.05)";
        }}
        onMouseLeave={(e) => {
          (e.currentTarget as HTMLDivElement).style.borderColor = "rgba(140, 160, 220, 0.07)";
          (e.currentTarget as HTMLDivElement).style.boxShadow = "0 2px 14px rgba(0, 0, 15, 0.55), 0 0 0 1px rgba(255, 255, 255, 0.032)";
        }}
      >
        <CollapsibleTrigger
          className="flex w-full items-center gap-4 cursor-pointer"
          style={{ padding: "16px" }}
          aria-label={
            isExpanded
              ? `Recolher detalhes de ${client.name}`
              : `Expandir detalhes de ${client.name}`
          }
        >
          {/* Status icon */}
          <div
            className="relative shrink-0 flex items-center justify-center rounded-lg"
            style={{
              width: "42px",
              height: "42px",
              backgroundColor: "#090d1f",
              border: `2px solid ${strokeColor}`,
            }}
          >
            {severity === "crit" && (
              <span
                className="pulse-ring"
                style={{ borderRadius: "10px" }}
              />
            )}
            {severity === "ok" && (
              <Shield className="shrink-0" style={{ width: "20px", height: "20px", color: strokeColor }} />
            )}
            {severity === "warn" && (
              <AlertTriangle className="shrink-0" style={{ width: "20px", height: "20px", color: strokeColor }} />
            )}
            {severity === "crit" && (
              <FireWallIcon color={strokeColor} size={20} />
            )}
          </div>

          {/* Client name */}
          <div className="flex flex-col items-start min-w-0 mr-auto">
            <span className="text-[17px] font-semibold text-white truncate max-w-[200px]">
              {client.name}
            </span>
          </div>

          {/* Monitor metrics */}
          <div className="flex items-center">
            {indicators.map(([key, indicator], idx) => (
              <div key={key} className="flex items-center">
                {idx > 0 && (
                  <div style={{ width: "1px", height: "32px", background: "rgba(255,255,255,0.06)", margin: "0 16px" }} />
                )}
                <StatusIndicator
                  monitorKey={key}
                  status={indicator.status}
                  label={indicator.label}
                />
              </div>
            ))}
          </div>

          {/* Security Score */}
          <SecurityScoreBadge score={client.security_score} />

          {/* Chevron */}
          {isExpanded ? (
            <ChevronDown className="shrink-0 text-[#6a8099]" style={{ width: "16px", height: "16px" }} />
          ) : (
            <ChevronRight className="shrink-0 text-[#6a8099]" style={{ width: "16px", height: "16px" }} />
          )}
        </CollapsibleTrigger>
        <CollapsibleContent className="transition-all duration-200 ease-out data-[state=closed]:animate-collapse data-[state=open]:animate-expand">
          <ExpandedClientView client={client} />
        </CollapsibleContent>
      </div>
    </Collapsible>
  );
}
