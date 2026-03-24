import { ExternalLink } from "lucide-react";
import type { CveFinding } from "@/types";

interface CveListItemProps {
  finding: CveFinding;
}

const severityColorMap: Record<string, string> = {
  CRITICAL: "bg-[#E24B4A]",
  HIGH: "bg-[#E24B4A]",
  MEDIUM: "bg-[#EF9F27]",
  LOW: "bg-[#5DCAA5]",
  NONE: "bg-[#4a5a6d]",
};

function getSeverityDotColor(severity: string | null): string {
  if (!severity) return "bg-[#4a5a6d]";
  return severityColorMap[severity.toUpperCase()] || "bg-[#4a5a6d]";
}

export function CveListItem({ finding }: CveListItemProps) {
  const dotColor = getSeverityDotColor(finding.cvss_severity);

  return (
    <div className="flex items-center gap-2 rounded px-2 py-1.5 transition-colors hover:bg-[#111E3A]">
      {/* Severity dot */}
      <span className={`size-2 shrink-0 rounded-full ${dotColor}`} />

      {/* CVE ID */}
      <span className="shrink-0 font-mono text-sm text-white">
        {finding.cve_id}
      </span>

      {/* Technology name */}
      <span className="truncate text-sm text-[#6b7a8d]">
        {finding.technology_name}
        {finding.technology_version ? ` ${finding.technology_version}` : ""}
      </span>

      {/* CVSS score badge */}
      {finding.cvss_score !== null && (
        <span className="shrink-0 rounded bg-[#1a2844] px-1.5 py-0.5 text-xs text-white">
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
