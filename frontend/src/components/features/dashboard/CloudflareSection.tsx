import { Cloud } from "lucide-react";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Progress } from "@/components/ui/progress";
import type { CloudflareData } from "@/types";

interface CloudflareSectionProps {
  cfData: CloudflareData;
}

function formatBytes(bytes: number): string {
  if (bytes >= 1_073_741_824) return `${(bytes / 1_073_741_824).toFixed(1)} GB`;
  if (bytes >= 1_048_576) return `${(bytes / 1_048_576).toFixed(1)} MB`;
  if (bytes >= 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${bytes} B`;
}

export function CloudflareSection({ cfData }: CloudflareSectionProps) {
  // Error state
  if (cfData.error) {
    return (
      <div className="rounded-lg border border-[rgba(140,160,220,0.07)] bg-[#0c1228] p-4">
        <div className="flex items-center gap-2">
          <Cloud className="size-4 text-[#6a8099]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
            Cloudflare
          </span>
        </div>
        <p className="mt-2 text-sm text-[#f03c3c]">
          Erro ao conectar com Cloudflare. Verifique o token de API.
        </p>
      </div>
    );
  }

  const lastPullDate = cfData.last_pull
    ? new Date(cfData.last_pull + "Z").toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo" })
    : null;

  const wafCount = cfData.waf?.events?.length ?? 0;
  const ddosMitigated = cfData.ddos?.mitigated_requests ?? 0;
  const botsAutomated = cfData.bots?.automated_pct ?? 0;
  const botsLikelyAutomated = cfData.bots?.likely_automated_pct ?? 0;
  const botsHuman = cfData.bots?.human_pct ?? 0;
  const bandwidthTotal = cfData.bandwidth?.total_bytes ?? 0;
  const bandwidthCached = cfData.bandwidth?.cached_bytes ?? 0;
  const bandwidthCachePct = cfData.bandwidth?.cache_pct ?? 0;

  return (
    <div className="rounded-lg border border-[rgba(140,160,220,0.07)] bg-[#0c1228] p-4">
      {/* Top row */}
      <div className="mb-3 flex items-center gap-2">
        <Cloud className="size-4 text-[#3b82f6]" />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
          Cloudflare
        </span>
        {lastPullDate && (
          <span className="ml-auto text-xs text-[#6a8099]">
            Ultima atualizacao: {lastPullDate}
          </span>
        )}
      </div>

      {/* Accordion sections */}
      <Accordion type="multiple" className="w-full">
        {/* WAF */}
        <AccordionItem value="waf" className="border-[rgba(140,160,220,0.07)]">
          <AccordionTrigger className="py-2 text-sm text-white hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Eventos WAF</span>
              <span className="text-xs text-[#8fa3b8]">
                {wafCount} eventos
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent className="text-sm text-[#8fa3b8]">
            {wafCount === 0 ? (
              <p>Nenhum evento WAF nas ultimas 24h</p>
            ) : (
              <p>{wafCount} eventos nas ultimas 24h</p>
            )}
          </AccordionContent>
        </AccordionItem>

        {/* DDoS */}
        <AccordionItem value="ddos" className="border-[rgba(140,160,220,0.07)]">
          <AccordionTrigger className="py-2 text-sm text-white hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Mitigacao DDoS</span>
              <span className="text-xs text-[#8fa3b8]">
                {ddosMitigated} mitigadas
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent className="text-sm text-[#8fa3b8]">
            {ddosMitigated === 0 ? (
              <p>Nenhuma atividade DDoS detectada</p>
            ) : (
              <p>
                {ddosMitigated} requisicoes mitigadas nas ultimas 24h
              </p>
            )}
          </AccordionContent>
        </AccordionItem>

        {/* Bots */}
        <AccordionItem value="bots" className="border-[rgba(140,160,220,0.07)]">
          <AccordionTrigger className="py-2 text-sm text-white hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Bot Scores</span>
              <span className="text-xs text-[#8fa3b8]">
                {botsAutomated}% auto
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent>
            <div className="space-y-3 py-1">
              <div>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-[#8fa3b8]">Automatizado</span>
                  <span className="text-white">{botsAutomated}%</span>
                </div>
                <Progress value={botsAutomated} className="h-1.5" />
              </div>
              <div>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-[#8fa3b8]">Provavelmente automatizado</span>
                  <span className="text-white">{botsLikelyAutomated}%</span>
                </div>
                <Progress value={botsLikelyAutomated} className="h-1.5" />
              </div>
              <div>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-[#8fa3b8]">Humano</span>
                  <span className="text-white">{botsHuman}%</span>
                </div>
                <Progress value={botsHuman} className="h-1.5" />
              </div>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* Bandwidth */}
        <AccordionItem value="bandwidth" className="border-[rgba(140,160,220,0.07)]">
          <AccordionTrigger className="py-2 text-sm text-white hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Bandwidth e Cache</span>
              <span className="text-xs text-[#8fa3b8]">
                {formatBytes(bandwidthTotal)}
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent className="text-sm text-[#8fa3b8]">
            <div className="space-y-1">
              <p>Total: {formatBytes(bandwidthTotal)}</p>
              <p>Em cache: {formatBytes(bandwidthCached)} ({bandwidthCachePct}%)</p>
            </div>
          </AccordionContent>
        </AccordionItem>
      </Accordion>
    </div>
  );
}
