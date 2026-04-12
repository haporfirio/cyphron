import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";
import { ChevronDown } from "lucide-react";

interface AlertTypeFilterProps {
  value: string;
  onChange: (value: string) => void;
}

const TYPE_OPTIONS = [
  { value: "all", label: "Todos" },
  { value: "uptime", label: "Uptime" },
  { value: "ssl", label: "SSL" },
  { value: "domain", label: "Domínio" },
  { value: "blacklist", label: "Blacklist" },
  { value: "cve", label: "CVE" },
  { value: "log", label: "Log Analysis" },
] as const;

/** Maps filter category to individual alert_type values */
export const ALERT_TYPE_CATEGORY_MAP: Record<string, string[]> = {
  uptime: ["uptime_down", "uptime_slow"],
  ssl: ["ssl_expiring"],
  domain: ["domain_expiring"],
  blacklist: ["blacklist_listed"],
  cve: ["cve_critical", "cve_high"],
  log: [
    "sqli",
    "xss",
    "brute_force",
    "traversal",
    "ssrf",
    "rate_spike",
    "geo_anomaly",
    "malicious_ua",
  ],
};

export function AlertTypeFilter({ value, onChange }: AlertTypeFilterProps) {
  const selectedLabel =
    TYPE_OPTIONS.find((o) => o.value === value)?.label ?? "Todos";

  return (
    <div className="flex items-center gap-2">
      <span className="text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
        Tipo
      </span>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="outline" size="sm" className="gap-1">
            {selectedLabel}
            <ChevronDown className="size-3.5" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent>
          {TYPE_OPTIONS.map((opt) => (
            <DropdownMenuItem
              key={opt.value}
              onClick={() => onChange(opt.value)}
            >
              {opt.label}
            </DropdownMenuItem>
          ))}
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}
