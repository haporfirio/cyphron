import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import type { LogDetection } from "@/types";

interface DetectionListItemProps {
  detection: LogDetection;
}

const severityColorMap: Record<string, string> = {
  CRITICAL: "bg-[#E24B4A]",
  HIGH: "bg-[#E24B4A]",
  INFO: "bg-[#EF9F27]",
};

function getSeverityDotColor(severity: string): string {
  return severityColorMap[severity.toUpperCase()] || "bg-[#6a8099]";
}

export function DetectionListItem({ detection }: DetectionListItemProps) {
  const dotColor = getSeverityDotColor(detection.severity);

  return (
    <div className="flex items-center gap-2 py-1.5">
      {/* Severity dot */}
      <span className={`size-2 shrink-0 rounded-full ${dotColor}`} />

      {/* Detection type */}
      <span className="shrink-0 text-xs uppercase tracking-[0.05em] text-white">
        {detection.detection_type}
      </span>

      {/* Source IP */}
      {detection.source_ip && (
        <span className="shrink-0 font-mono text-xs text-[#8fa3b8]">
          {detection.source_ip}
        </span>
      )}

      {/* Description excerpt */}
      <span className="flex-1 truncate text-xs text-[#8fa3b8]">
        {detection.description}
      </span>

      {/* Relative time */}
      <span className="shrink-0 text-xs text-[#6a8099]">
        {formatDistanceToNow(new Date(detection.detected_at), {
          addSuffix: true,
          locale: ptBR,
        })}
      </span>
    </div>
  );
}
