import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import type { LogDetection } from "@/types";

interface DetectionListItemProps {
  detection: LogDetection;
}

const severityColorMap: Record<string, string> = {
  CRITICAL: "bg-[#ef4444]",
  HIGH: "bg-[#ef4444]",
  INFO: "bg-[#f59e0b]",
};

function getSeverityDotColor(severity: string): string {
  return severityColorMap[severity.toUpperCase()] || "bg-[#64748b]";
}

export function DetectionListItem({ detection }: DetectionListItemProps) {
  const dotColor = getSeverityDotColor(detection.severity);

  return (
    <div className="flex items-center gap-2 py-1.5">
      {/* Severity dot */}
      <span className={`size-2 shrink-0 rounded-full ${dotColor}`} />

      {/* Detection type */}
      <span className="shrink-0 text-xs uppercase tracking-[0.05em] text-[#e2e8f0]">
        {detection.detection_type}
      </span>

      {/* Source IP */}
      {detection.source_ip && (
        <span className="shrink-0 font-mono text-xs text-[#94a3b8]">
          {detection.source_ip}
        </span>
      )}

      {/* Description excerpt */}
      <span className="flex-1 truncate text-xs text-[#94a3b8]">
        {detection.description}
      </span>

      {/* Relative time */}
      <span className="shrink-0 text-xs text-[#64748b]">
        {formatDistanceToNow(new Date(detection.detected_at), {
          addSuffix: true,
          locale: ptBR,
        })}
      </span>
    </div>
  );
}
