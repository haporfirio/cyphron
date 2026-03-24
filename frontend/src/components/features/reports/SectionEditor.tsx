import { useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  GripVertical,
  Sparkles,
} from "lucide-react";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Switch } from "@/components/ui/switch";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import type { ReportSection } from "@/types";

const SECTION_LABELS: Record<string, string> = {
  executive_summary: "Resumo Executivo",
  security_score: "Security Score",
  uptime: "Uptime e Performance",
  ssl: "Certificados SSL",
  domain: "Expiracao de Dominios",
  blacklist: "Blacklist e Reputacao IP",
  logs: "Analise de Logs e Ataques",
  cves: "Vulnerabilidades (CVEs)",
  cloudflare: "Cloudflare Security",
  ai_summary: "Resumo AI",
  recommendations: "Recomendacoes",
};

interface SectionEditorProps {
  section: ReportSection;
  index: number;
  onChange: (key: string, field: string, value: string | boolean) => void;
}

export function SectionEditor({
  section,
  index,
  onChange,
}: SectionEditorProps) {
  const [isOpen, setIsOpen] = useState(section.enabled);

  const defaultLabel =
    SECTION_LABELS[section.key] || section.key;

  return (
    <Collapsible open={isOpen} onOpenChange={setIsOpen}>
      <div
        className={`rounded-lg border transition-colors ${
          section.enabled
            ? "border-[#1a2844] bg-[#0D1630]"
            : "border-[#1a2844]/50 bg-[#0D1630]/50 opacity-60"
        }`}
      >
        <CollapsibleTrigger asChild>
          <button className="flex w-full items-center gap-3 p-4 text-left">
            <GripVertical className="size-4 text-[#4a5a6d]" />
            <span className="flex size-6 items-center justify-center rounded bg-[#1a2844] text-xs font-medium text-[#6b7a8d]">
              {index + 1}
            </span>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-white">
                  {section.heading || defaultLabel}
                </span>
                {section.ai_generated && (
                  <Sparkles className="size-3 text-[#0066FF]" />
                )}
              </div>
            </div>
            <div
              className="mr-2"
              onClick={(e) => e.stopPropagation()}
            >
              <Switch
                checked={section.enabled}
                onCheckedChange={(checked) =>
                  onChange(section.key, "enabled", checked)
                }
              />
            </div>
            {isOpen ? (
              <ChevronDown className="size-4 text-[#6b7a8d]" />
            ) : (
              <ChevronRight className="size-4 text-[#6b7a8d]" />
            )}
          </button>
        </CollapsibleTrigger>

        <CollapsibleContent>
          <div className="flex flex-col gap-3 border-t border-[#1a2844] p-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-[#6b7a8d]">
                Titulo da secao
              </label>
              <Input
                value={section.heading}
                onChange={(e) =>
                  onChange(section.key, "heading", e.target.value)
                }
                className="border-[#1a2844] bg-[#0A1024] text-white"
                placeholder={defaultLabel}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-[#6b7a8d]">
                Conteudo
              </label>
              <Textarea
                value={section.content}
                onChange={(e) =>
                  onChange(section.key, "content", e.target.value)
                }
                className="min-h-[120px] border-[#1a2844] bg-[#0A1024] text-white text-sm leading-relaxed"
                placeholder="Conteudo da secao..."
              />
            </div>
          </div>
        </CollapsibleContent>
      </div>
    </Collapsible>
  );
}
