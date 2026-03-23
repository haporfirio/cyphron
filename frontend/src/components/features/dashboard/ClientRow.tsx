import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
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

export function ClientRow({ client }: ClientRowProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  const indicators = Object.entries(client.health_status) as [
    string,
    { status: "ok" | "warn" | "crit" | "pending"; label: string },
  ][];

  return (
    <Collapsible open={isExpanded} onOpenChange={setIsExpanded}>
      <div className="mb-2 overflow-hidden rounded-lg border border-[#334155] bg-[#1e293b] transition-colors duration-200 hover:bg-[#334155]">
        <CollapsibleTrigger
          className="flex w-full items-center gap-3 px-4 py-3"
          aria-label={
            isExpanded
              ? `Recolher detalhes de ${client.name}`
              : `Expandir detalhes de ${client.name}`
          }
        >
          {isExpanded ? (
            <ChevronDown className="size-4 shrink-0 text-[#94a3b8]" />
          ) : (
            <ChevronRight className="size-4 shrink-0 text-[#94a3b8]" />
          )}
          <span className="flex-1 text-left font-medium text-[#e2e8f0]">
            {client.name}
          </span>
          <SecurityScoreBadge score={client.security_score} />
          <div className="flex items-center gap-4">
            {indicators.map(([key, indicator]) => (
              <StatusIndicator
                key={key}
                status={indicator.status}
                label={indicator.label}
              />
            ))}
          </div>
        </CollapsibleTrigger>
        <CollapsibleContent className="transition-all duration-200 ease-out data-[state=closed]:animate-collapse data-[state=open]:animate-expand">
          <ExpandedClientView client={client} />
        </CollapsibleContent>
      </div>
    </Collapsible>
  );
}
