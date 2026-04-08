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
      <div className="rounded-lg border border-[rgba(140,160,220,0.07)] border-l-[3px] border-l-[#4d70ff] bg-[#0c1228] p-4">
        <div className="mb-2 flex items-center gap-2">
          <Sparkles className="size-4 text-[#3b82f6]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
            Resumo AI
          </span>
        </div>
        <p className="text-sm text-[#8fa3b8]">Nenhum resumo disponível</p>
        <p className="mt-1 text-xs text-[#6a8099]">
          O resumo diário será gerado automaticamente às 03:00 (Horário de Brasília).
        </p>
        <div className="mt-3">
          <Button
            size="sm"
            onClick={handleGenerate}
            disabled={isGenerating}
            className="bg-[#4d70ff] text-white hover:bg-[#3a5ae0]"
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

  const generatedDate = new Date(summary.generated_at + "Z").toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo" });

  return (
    <div className="rounded-lg border border-[rgba(140,160,220,0.07)] border-l-[3px] border-l-[#4d70ff] bg-[#0c1228] p-4">
      {/* Top row */}
      <div className="mb-3 space-y-1">
        <div className="flex items-center gap-2">
          <Sparkles className="size-4 text-[#3b82f6]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
            Resumo AI
          </span>
        </div>
        <div className="flex items-center justify-between gap-2">
          <span className="rounded bg-[#1a2540] px-1.5 py-0.5 text-xs font-semibold uppercase tracking-[0.10em] text-[#8fa3b8] truncate">
            {summary.model_used}
          </span>
          <span className="shrink-0 text-xs text-[#6a8099]">
            Gerado em {generatedDate}
          </span>
        </div>
      </div>

      {/* Summary body */}
      <div className="mb-3 text-sm leading-relaxed text-white space-y-2">
        {summary.content.split('\n').filter(Boolean).map((paragraph, i) => {
          const parts = paragraph.split(/(\*\*.*?\*\*)/g);
          return (
            <p key={i}>
              {parts.map((part, j) =>
                part.startsWith('**') && part.endsWith('**')
                  ? <strong key={j} className="font-semibold text-[#c0d0e8]">{part.slice(2, -2)}</strong>
                  : part
              )}
            </p>
          );
        })}
      </div>

      {/* Footer */}
      <Button
        size="sm"
        onClick={handleGenerate}
        disabled={isGenerating}
        className="bg-[#4d70ff] text-white hover:bg-[#3a5ae0]"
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
