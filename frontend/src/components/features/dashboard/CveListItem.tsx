import { ExternalLink } from "lucide-react";
import type { CveFinding } from "@/types";

interface CveListItemProps {
  finding: CveFinding;
}

const severityColorMap: Record<string, string> = {
  CRITICAL: "bg-[#ef4444]",
  HIGH: "bg-[#ef4444]",
  MEDIUM: "bg-[#f59e0b]",
  LOW: "bg-[#22c55e]",
  NONE: "bg-[#64748b]",
};

function getSeverityDotColor(severity: string | null): string {
  if (!severity) return "bg-[#64748b]";
  return severityColorMap[severity.toUpperCase()] || "bg-[#64748b]";
}

export function CveListItem({ finding }: CveListItemProps) {
  const dotColor = getSeverityDotColor(finding.cvss_severity);

  return (
    <div className="flex items-center gap-2 rounded px-2 py-1.5 transition-colors hover:bg-[#334155]">
      {/* Severity dot */}
      <span className={`size-2 shrink-0 rounded-full ${dotColor}`} />

      {/* CVE ID */}
      <span className="shrink-0 font-mono text-sm text-[#e2e8f0]">
        {finding.cve_id}
      </span>

      {/* Technology name */}
      <span className="truncate text-sm text-[#94a3b8]">
        {finding.technology_name}
        {finding.technology_version ? ` ${finding.technology_version}` : ""}
      </span>

      {/* CVSS score badge */}
      {finding.cvss_score !== null && (
        <span className="shrink-0 rounded bg-[#334155] px-1.5 py-0.5 text-xs text-[#e2e8f0]">
          CVSS {finding.cvss_score.toFixed(1)}
        </span>
      )}

      {/* External link to NVD */}
      <a
        href={finding.nvd_url}
        target="_blank"
        rel="noopener noreferrer"
        className="shrink-0 text-[#0066FF] transition-colors hover:text-[#3388ff]"
        aria-label={`Ver ${finding.cve_id} no NVD`}
      >
        <ExternalLink className="size-3.5" />
      </a>
    </div>
  );
}
