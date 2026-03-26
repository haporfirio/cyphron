import { ExternalLink } from "lucide-react";
import type { CveFinding } from "@/types";

interface CveListItemProps {
  finding: CveFinding;
}

const severityDotMap: Record<string, { color: string; glow: string }> = {
  CRITICAL: { color: "#f03c3c", glow: "rgba(240,60,60,0.55)" },
  HIGH:     { color: "#f5a31a", glow: "rgba(245,163,26,0.55)" },
  MEDIUM:   { color: "#f5a31a", glow: "rgba(245,163,26,0.4)" },
  LOW:      { color: "#1dc87a", glow: "rgba(29,200,122,0.45)" },
  NONE:     { color: "#6a8099", glow: "transparent" },
};

const cvssStyleMap: Record<string, { bg: string; text: string; border: string }> = {
  CRITICAL: { bg: "rgba(220,38,38,0.16)", text: "#fca5a5", border: "rgba(220,38,38,0.32)" },
  HIGH:     { bg: "rgba(234,88,12,0.14)", text: "#fdba74", border: "rgba(234,88,12,0.28)" },
  MEDIUM:   { bg: "rgba(202,138,4,0.14)",  text: "#fde047", border: "rgba(202,138,4,0.28)" },
  LOW:      { bg: "rgba(71,85,105,0.28)",  text: "#94a3b8", border: "rgba(71,85,105,0.45)" },
  NONE:     { bg: "rgba(71,85,105,0.28)",  text: "#94a3b8", border: "rgba(71,85,105,0.45)" },
};

function getDotStyle(severity: string | null) {
  if (!severity) return severityDotMap.NONE;
  return severityDotMap[severity.toUpperCase()] ?? severityDotMap.NONE;
}

function getCvssStyle(severity: string | null) {
  if (!severity) return cvssStyleMap.NONE;
  return cvssStyleMap[severity.toUpperCase()] ?? cvssStyleMap.NONE;
}

export function CveListItem({ finding }: CveListItemProps) {
  const dot = getDotStyle(finding.cvss_severity);
  const badge = getCvssStyle(finding.cvss_severity);

  return (
    <div className="flex items-center gap-2 rounded px-2 py-1.5 transition-colors duration-150 hover:bg-[rgba(255,255,255,0.03)]">
      {/* Severity dot with glow */}
      <span
        className="shrink-0 rounded-full"
        style={{
          width: "8px",
          height: "8px",
          backgroundColor: dot.color,
          boxShadow: `0 0 6px ${dot.glow}`,
        }}
      />

      {/* CVE ID */}
      <span className="shrink-0 text-sm text-white" style={{ fontFamily: "'Fira Code', monospace" }}>
        {finding.cve_id}
      </span>

      {/* Technology name */}
      <span className="truncate text-sm text-[#8fa3b8]">
        {finding.technology_name}
        {finding.technology_version ? ` ${finding.technology_version}` : ""}
      </span>

      {/* CVSS score badge */}
      {finding.cvss_score !== null && (
        <span
          className="shrink-0 rounded px-1.5 py-0.5 text-xs"
          style={{
            fontFamily: "'Fira Code', monospace",
            backgroundColor: badge.bg,
            color: badge.text,
            border: `1px solid ${badge.border}`,
          }}
        >
          {finding.cvss_score.toFixed(1)}
        </span>
      )}

      {/* External link to NVD */}
      <a
        href={finding.nvd_url}
        target="_blank"
        rel="noopener noreferrer"
        className="shrink-0 transition-colors duration-150"
        style={{ color: "#4d70ff", opacity: 0.5 }}
        onMouseEnter={(e) => { (e.currentTarget as HTMLAnchorElement).style.opacity = '1'; }}
        onMouseLeave={(e) => { (e.currentTarget as HTMLAnchorElement).style.opacity = '0.5'; }}
        aria-label={`Ver ${finding.cve_id} no NVD`}
      >
        <ExternalLink className="size-3.5" />
      </a>
    </div>
  );
}
