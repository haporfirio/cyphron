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

export function CloudflareSection({ cfData }: CloudflareSectionProps) {
  // Error state
  if (cfData.error) {
    return (
      <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
        <div className="flex items-center gap-2">
          <Cloud className="size-4 text-[#64748b]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
            Cloudflare
          </span>
        </div>
        <p className="mt-2 text-sm text-[#ef4444]">
          Erro ao conectar com Cloudflare. Verifique o token de API.
        </p>
      </div>
    );
  }

  const lastPullDate = cfData.last_pull
    ? new Date(cfData.last_pull).toLocaleString("pt-BR")
    : null;

  return (
    <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
      {/* Top row */}
      <div className="mb-3 flex items-center gap-2">
        <Cloud className="size-4 text-[#3b82f6]" />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
          Cloudflare
        </span>
        {lastPullDate && (
          <span className="ml-auto text-xs text-[#64748b]">
            Ultima atualizacao: {lastPullDate}
          </span>
        )}
      </div>

      {/* Accordion sections */}
      <Accordion type="multiple" className="w-full">
        {/* WAF */}
        <AccordionItem value="waf" className="border-[#334155]">
          <AccordionTrigger className="py-2 text-sm text-[#e2e8f0] hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Eventos WAF</span>
              <span className="text-xs text-[#94a3b8]">
                {cfData.waf.count} eventos
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent className="text-sm text-[#94a3b8]">
            {cfData.waf.count === 0 ? (
              <p>Nenhum evento WAF nas ultimas 24h</p>
            ) : (
              <p>{cfData.waf.count} eventos nas ultimas 24h</p>
            )}
          </AccordionContent>
        </AccordionItem>

        {/* DDoS */}
        <AccordionItem value="ddos" className="border-[#334155]">
          <AccordionTrigger className="py-2 text-sm text-[#e2e8f0] hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Mitigacao DDoS</span>
              <span className="text-xs text-[#94a3b8]">
                {cfData.ddos.mitigated_count} mitigadas
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent className="text-sm text-[#94a3b8]">
            {cfData.ddos.mitigated_count === 0 ? (
              <p>Nenhuma atividade DDoS detectada</p>
            ) : (
              <p>
                {cfData.ddos.mitigated_count} requisicoes mitigadas nas ultimas 24h
              </p>
            )}
          </AccordionContent>
        </AccordionItem>

        {/* Bots */}
        <AccordionItem value="bots" className="border-[#334155]">
          <AccordionTrigger className="py-2 text-sm text-[#e2e8f0] hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Bot Scores</span>
              <span className="text-xs text-[#94a3b8]">
                {cfData.bots.automated}% auto
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent>
            <div className="space-y-3 py-1">
              <div>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-[#94a3b8]">Automatizado</span>
                  <span className="text-[#e2e8f0]">{cfData.bots.automated}%</span>
                </div>
                <Progress value={cfData.bots.automated} className="h-1.5" />
              </div>
              <div>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-[#94a3b8]">Provavelmente automatizado</span>
                  <span className="text-[#e2e8f0]">{cfData.bots.likely_automated}%</span>
                </div>
                <Progress value={cfData.bots.likely_automated} className="h-1.5" />
              </div>
              <div>
                <div className="mb-1 flex items-center justify-between text-xs">
                  <span className="text-[#94a3b8]">Humano</span>
                  <span className="text-[#e2e8f0]">{cfData.bots.human}%</span>
                </div>
                <Progress value={cfData.bots.human} className="h-1.5" />
              </div>
            </div>
          </AccordionContent>
        </AccordionItem>

        {/* Bandwidth */}
        <AccordionItem value="bandwidth" className="border-[#334155]">
          <AccordionTrigger className="py-2 text-sm text-[#e2e8f0] hover:no-underline">
            <div className="flex w-full items-center justify-between pr-2">
              <span>Bandwidth e Cache</span>
              <span className="text-xs text-[#94a3b8]">
                {cfData.bandwidth.total}
              </span>
            </div>
          </AccordionTrigger>
          <AccordionContent className="text-sm text-[#94a3b8]">
            <div className="space-y-1">
              <p>Total: {cfData.bandwidth.total}</p>
              <p>Em cache: {cfData.bandwidth.cached} ({cfData.bandwidth.cache_pct}%)</p>
            </div>
          </AccordionContent>
        </AccordionItem>
      </Accordion>
    </div>
  );
}
