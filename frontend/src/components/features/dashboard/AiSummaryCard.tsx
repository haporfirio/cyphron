import { useState } from "react";
import { Sparkles, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import type { AiSummaryData } from "@/types";
import { triggerAiSummary } from "@/api/dashboard";

interface AiSummaryCardProps {
  summary: AiSummaryData | null | undefined;
  clientId: number;
}

export function AiSummaryCard({ summary, clientId }: AiSummaryCardProps) {
  const [isGenerating, setIsGenerating] = useState(false);

  async function handleGenerate() {
    setIsGenerating(true);
    try {
      await triggerAiSummary(clientId);
      toast.success("Resumo gerado com sucesso.");
    } catch {
      toast.error("Erro ao gerar resumo. Tente novamente.");
    } finally {
      setIsGenerating(false);
    }
  }

  // Empty state
  if (!summary) {
    return (
      <div className="rounded-lg border border-[#1a2844] border-l-[3px] border-l-[#0066FF] bg-[#0D1630] p-4">
        <div className="mb-2 flex items-center gap-2">
          <Sparkles className="size-4 text-[#3b82f6]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#6b7a8d]">
            Resumo AI
          </span>
        </div>
        <p className="text-sm text-[#6b7a8d]">Nenhum resumo disponivel</p>
        <p className="mt-1 text-xs text-[#4a5a6d]">
          O resumo diario sera gerado automaticamente as 06:00 UTC.
        </p>
        <div className="mt-3">
          <Button
            size="sm"
            onClick={handleGenerate}
            disabled={isGenerating}
            className="bg-[#0066FF] text-white hover:bg-[#0052cc]"
          >
            {isGenerating ? (
              <>
                <Loader2 className="mr-1 size-3 animate-spin" />
                Gerando resumo...
              </>
            ) : (
              "Gerar Resumo"
            )}
          </Button>
        </div>
      </div>
    );
  }

  const generatedDate = new Date(summary.generated_at).toLocaleString("pt-BR");

  return (
    <div className="rounded-lg border border-[#1a2844] border-l-[3px] border-l-[#0066FF] bg-[#0D1630] p-4">
      {/* Top row */}
      <div className="mb-3 flex items-center gap-2">
        <Sparkles className="size-4 text-[#3b82f6]" />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#6b7a8d]">
          Resumo AI
        </span>
        <span className="rounded bg-[#1a2844] px-1.5 py-0.5 text-xs font-semibold uppercase tracking-[0.10em] text-[#6b7a8d]">
          {summary.model_used}
        </span>
        <span className="ml-auto text-xs text-[#4a5a6d]">
          Gerado em {generatedDate}
        </span>
      </div>

      {/* Summary body */}
      <div className="mb-3 text-sm leading-relaxed text-white">
        {summary.content}
      </div>

      {/* Footer */}
      <Button
        size="sm"
        onClick={handleGenerate}
        disabled={isGenerating}
        className="bg-[#0066FF] text-white hover:bg-[#0052cc]"
      >
        {isGenerating ? (
          <>
            <Loader2 className="mr-1 size-3 animate-spin" />
            Gerando resumo...
          </>
        ) : (
          "Gerar Resumo"
        )}
      </Button>
    </div>
  );
}
