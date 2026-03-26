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
            ? "border-[#283d58] bg-[#141f35]"
            : "border-[#283d58]/50 bg-[#141f35]/50 opacity-60"
        }`}
      >
        <CollapsibleTrigger asChild>
          <button className="flex w-full items-center gap-3 p-4 text-left">
            <GripVertical className="size-4 text-[#6a8099]" />
            <span className="flex size-6 items-center justify-center rounded bg-[#283d58] text-xs font-medium text-[#8fa3b8]">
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
              <ChevronDown className="size-4 text-[#8fa3b8]" />
            ) : (
              <ChevronRight className="size-4 text-[#8fa3b8]" />
            )}
          </button>
        </CollapsibleTrigger>

        <CollapsibleContent>
          <div className="flex flex-col gap-3 border-t border-[#283d58] p-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-[#8fa3b8]">
                Titulo da secao
              </label>
              <Input
                value={section.heading}
                onChange={(e) =>
                  onChange(section.key, "heading", e.target.value)
                }
                className="border-[#283d58] bg-[#0c1525] text-white"
                placeholder={defaultLabel}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-[#8fa3b8]">
                Conteudo
              </label>
              <Textarea
                value={section.content}
                onChange={(e) =>
                  onChange(section.key, "content", e.target.value)
                }
                className="min-h-[120px] border-[#283d58] bg-[#0c1525] text-white text-sm leading-relaxed"
                placeholder="Conteudo da secao..."
              />
            </div>
          </div>
        </CollapsibleContent>
      </div>
    </Collapsible>
  );
}
