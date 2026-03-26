import { useState } from "react";
import { ChevronDown, ChevronRight, Shield } from "lucide-react";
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
  ok: "#5DCAA5",
  warn: "#EF9F27",
  crit: "#E24B4A",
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
        className="overflow-hidden border bg-[#141f35] transition-[border-color] duration-200 hover:border-[#3a5472]"
        style={{ borderRadius: "10px", borderColor: "#283d58" }}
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
            className="shrink-0 flex items-center justify-center rounded-lg"
            style={{
              width: "42px",
              height: "42px",
              backgroundColor: "#1b2b42",
              border: `2px solid ${strokeColor}`,
            }}
          >
            <Shield
              className="shrink-0"
              style={{ width: "20px", height: "20px", color: strokeColor }}
            />
          </div>

          {/* Client name */}
          <div className="flex flex-col items-start min-w-0 mr-auto">
            <span className="text-[14px] font-medium text-white truncate max-w-[200px]">
              {client.name}
            </span>
          </div>

          {/* Monitor metrics */}
          <div className="flex items-center gap-5">
            {indicators.map(([key, indicator]) => (
              <StatusIndicator
                key={key}
                monitorKey={key}
                status={indicator.status}
                label={indicator.label}
              />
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
