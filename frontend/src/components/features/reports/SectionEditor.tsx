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
  domain: "Expiração de Domínios",
  blacklist: "Blacklist e Reputação IP",
  logs: "Análise de Logs e Ataques",
  cves: "Vulnerabilidades (CVEs)",
  cloudflare: "Cloudflare Security",
  ai_summary: "Resumo AI",
  recommendations: "Recomendações",
  lgpd: "LGPD Compliance",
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

  const defaultLabel = SECTION_LABELS[section.key] || section.key;

  return (
    <Collapsible open={isOpen} onOpenChange={setIsOpen}>
      <div
        className={`rounded-xl border transition-colors ${
          section.enabled
            ? "border-border bg-bg-card"
            : "border-border/50 bg-bg-card/50 opacity-60"
        }`}
      >
        <CollapsibleTrigger asChild>
          <button className="flex w-full items-center gap-3 p-4 text-left">
            <GripVertical className="size-4 text-text-muted" />
            <span className="flex size-6 items-center justify-center rounded bg-bg-surface text-xs font-medium text-text-secondary">
              {index + 1}
            </span>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-text-primary">
                  {section.heading || defaultLabel}
                </span>
                {section.ai_generated && (
                  <Sparkles className="size-3 text-accent" />
                )}
              </div>
            </div>
            <div className="mr-2" onClick={(e) => e.stopPropagation()}>
              <Switch
                checked={section.enabled}
                onCheckedChange={(checked) =>
                  onChange(section.key, "enabled", checked)
                }
              />
            </div>
            {isOpen ? (
              <ChevronDown className="size-4 text-text-secondary" />
            ) : (
              <ChevronRight className="size-4 text-text-secondary" />
            )}
          </button>
        </CollapsibleTrigger>

        <CollapsibleContent>
          <div className="flex flex-col gap-3 border-t border-border p-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-text-secondary">
                Título da seção
              </label>
              <Input
                value={section.heading}
                onChange={(e) =>
                  onChange(section.key, "heading", e.target.value)
                }
                className="border-border bg-bg-surface text-text-primary"
                placeholder={defaultLabel}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-text-secondary">
                Conteúdo
              </label>
              <Textarea
                value={section.content}
                onChange={(e) =>
                  onChange(section.key, "content", e.target.value)
                }
                className="min-h-[120px] border-border bg-bg-surface text-text-primary text-sm leading-relaxed"
                placeholder="Conteúdo da seção..."
              />
            </div>
          </div>
        </CollapsibleContent>
      </div>
    </Collapsible>
  );
}
