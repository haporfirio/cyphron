import { FileText, Info } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import type { LogData } from "@/types";
import { LogVolumeSparkline } from "./LogVolumeSparkline";
import { DetectionListItem } from "./DetectionListItem";

interface LogAnalysisBlockProps {
  logData?: LogData;
  clientId: number;
}

function getThresholdColor(detectionCount: number): string {
  if (detectionCount === 0) return "text-[#22c55e]";
  return "text-[#f59e0b]";
}

export function LogAnalysisBlock({ logData }: LogAnalysisBlockProps) {
  // No log data at all
  if (!logData || !logData.has_api_key) {
    return (
      <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
        <div className="mb-2 flex items-center gap-2">
          <FileText className="size-4 text-[#64748b]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
            Analise de Logs
          </span>
        </div>
        <p className="text-sm text-[#94a3b8]">Nenhum log recebido</p>
        <p className="mt-1 text-xs text-[#64748b]">
          Configure o envio de logs para ativar a analise. Ver instrucoes abaixo.
        </p>
      </div>
    );
  }

  const { volume, detections, detection_count, baseline_avg, baseline_days } = logData;
  const iconColor = getThresholdColor(detection_count);
  const recentDetections = detections.slice(0, 5);

  return (
    <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
      {/* Top row: icon + label + detection count */}
      <div className="mb-3 flex items-center gap-2">
        <FileText className={`size-4 ${iconColor}`} />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
          Analise de Logs
        </span>
        {detection_count > 0 && (
          <Badge className="bg-[#f59e0b] text-xs text-white hover:bg-[#d97706]">
            {detection_count} deteccoes
          </Badge>
        )}
      </div>

      {/* Volume sparkline */}
      <div className="mb-3">
        <LogVolumeSparkline data={volume} />
        <div className="mt-1 flex items-center justify-between">
          <span className="text-xs text-[#94a3b8]">
            Volume de Requisicoes (24h)
          </span>
          {baseline_avg !== null && (
            <span className="text-xs text-[#64748b]">
              Baseline: {baseline_avg.toFixed(0)} req/5min
            </span>
          )}
        </div>
      </div>

      {/* Baseline learning notice */}
      {baseline_days < 7 && (
        <Alert className="mb-3 border-[#334155] bg-[#0f172a]">
          <Info className="size-4 text-[#0066FF]" />
          <AlertDescription className="text-xs text-[#94a3b8]">
            Aprendendo baseline -- {baseline_days}/7 dias de dados coletados
          </AlertDescription>
        </Alert>
      )}

      {/* Detections */}
      {detection_count === 0 ? (
        <div>
          <p className="text-sm text-[#22c55e]">Nenhuma anomalia detectada</p>
          <p className="mt-1 text-xs text-[#64748b]">
            Trafego dentro dos padroes normais nas ultimas 24h.
          </p>
        </div>
      ) : (
        <div>
          <div className="flex flex-col gap-1">
            {recentDetections.map((detection) => (
              <DetectionListItem key={detection.id} detection={detection} />
            ))}
          </div>
          {detection_count > 5 && (
            <button
              type="button"
              className="mt-2 text-xs text-[#0066FF] transition-colors hover:text-[#3388ff]"
            >
              Ver todas as deteccoes
            </button>
          )}
        </div>
      )}
    </div>
  );
}
