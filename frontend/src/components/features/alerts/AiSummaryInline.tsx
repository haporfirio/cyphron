import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/lib/api-client";
import type { AiSummaryData } from "@/types";

interface AiSummaryInlineProps {
  alertId: number;
  alertType: string;
  existingSummary?: AiSummaryData | null;
}

const AI_ELIGIBLE_TYPES = new Set([
  "sqli",
  "xss",
  "brute_force",
  "traversal",
  "ssrf",
  "rate_spike",
  "geo_anomaly",
  "malicious_ua",
  "cve_critical",
  "cve_high",
]);

function triggerAlertAiSummary(
  alertId: number,
): Promise<AiSummaryData> {
  return apiClient<AiSummaryData>(
    `/api/monitors/ai/summary/alert/${alertId}`,
    { method: "POST" },
  );
}

function formatTimestamp(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function AiSummaryInline({
  alertId,
  alertType,
  existingSummary,
}: AiSummaryInlineProps) {
  const [summary, setSummary] = useState<AiSummaryData | null>(
    existingSummary ?? null,
  );

  const generateMutation = useMutation({
    mutationFn: () => triggerAlertAiSummary(alertId),
    onSuccess: (data) => {
      setSummary(data);
    },
    onError: () => {
      toast.error("Erro ao gerar resumo. Tente novamente.");
    },
  });

  // Only render for eligible alert types
  if (!AI_ELIGIBLE_TYPES.has(alertType)) {
    return null;
  }

  return (
    <section className="border-t border-[#1a2844] pt-6">
      <h2 className="mb-3 text-sm font-semibold text-white">
        Resumo AI da Anomalia
      </h2>

      {generateMutation.isPending ? (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-4 w-full bg-[#0D1630]" />
          <Skeleton className="h-4 w-4/5 bg-[#0D1630]" />
          <Skeleton className="h-4 w-3/5 bg-[#0D1630]" />
        </div>
      ) : summary ? (
        <div className="flex flex-col gap-3">
          <p className="text-sm leading-relaxed text-white">
            {summary.content}
          </p>
          <div className="flex items-center gap-2">
            <Badge
              variant="secondary"
              className="bg-[#1a2844] text-xs font-semibold uppercase tracking-[0.10em] text-[#6b7a8d]"
            >
              {summary.model_used}
            </Badge>
            <span className="text-xs text-[#6b7a8d]">
              {formatTimestamp(summary.generated_at)}
            </span>
          </div>
        </div>
      ) : (
        <Button
          className="bg-[#0066FF] text-white hover:bg-[#0066FF]/90"
          size="sm"
          onClick={() => generateMutation.mutate()}
        >
          <Sparkles className="size-4" />
          <span className="ml-1">Gerar Resumo AI</span>
        </Button>
      )}
    </section>
  );
}
