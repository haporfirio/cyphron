import { useState } from "react";
import { ShieldAlert, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import type { CveData } from "@/types";
import { triggerCveScan } from "@/api/dashboard";
import { CveListItem } from "./CveListItem";
import { TechnologyBadges } from "./TechnologyBadges";

interface CveMonitorBlockProps {
  cveData?: CveData;
  clientId: number;
}

function getHighestSeverityColor(counts: CveData["severity_counts"]): string {
  if (counts.critical > 0) return "text-[#ef4444]";
  if (counts.high > 0) return "text-[#ef4444]";
  if (counts.medium > 0) return "text-[#f59e0b]";
  if (counts.low > 0) return "text-[#22c55e]";
  return "text-[#22c55e]";
}

export function CveMonitorBlock({ cveData, clientId }: CveMonitorBlockProps) {
  const [isScanning, setIsScanning] = useState(false);

  async function handleForceScan() {
    setIsScanning(true);
    try {
      await triggerCveScan(clientId);
      toast.success("Scan de CVE iniciado. Resultados em alguns minutos.");
    } catch {
      toast.error("Erro ao iniciar scan de CVE.");
    } finally {
      setIsScanning(false);
    }
  }

  // Empty state: no scan ever run
  if (!cveData || !cveData.last_scan) {
    return (
      <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
        <div className="mb-2 flex items-center gap-2">
          <ShieldAlert className="size-4 text-[#64748b]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
            Vulnerabilidades (CVE)
          </span>
        </div>
        <p className="text-sm text-[#94a3b8]">Aguardando primeiro scan</p>
        <p className="mt-1 text-xs text-[#64748b]">
          O scan semanal sera executado automaticamente.
        </p>
        <div className="mt-3">
          <Button
            size="sm"
            onClick={handleForceScan}
            disabled={isScanning}
            className="bg-[#0066FF] text-white hover:bg-[#0052cc]"
          >
            {isScanning ? (
              <>
                <Loader2 className="mr-1 size-3 animate-spin" />
                Escaneando...
              </>
            ) : (
              "Forcar Scan"
            )}
          </Button>
        </div>
      </div>
    );
  }

  const { severity_counts, findings, technologies, last_scan } = cveData;
  const iconColor = getHighestSeverityColor(severity_counts);
  const totalCves = findings.length;

  // Clean state: scan done but no CVEs
  if (totalCves === 0) {
    const lastScanDate = new Date(last_scan).toLocaleDateString("pt-BR");
    const nextScanDate = cveData.next_scan
      ? new Date(cveData.next_scan).toLocaleDateString("pt-BR")
      : "automatico";

    return (
      <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
        <div className="mb-2 flex items-center gap-2">
          <ShieldAlert className="size-4 text-[#22c55e]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
            Vulnerabilidades (CVE)
          </span>
        </div>
        {technologies.length > 0 && (
          <div className="mb-3">
            <TechnologyBadges technologies={technologies} />
          </div>
        )}
        <p className="text-sm text-[#22c55e]">Nenhuma vulnerabilidade detectada</p>
        <p className="mt-1 text-xs text-[#64748b]">
          Ultimo scan em {lastScanDate}. Proximo scan em {nextScanDate}.
        </p>
        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-[#64748b]">
            Ultimo scan: {lastScanDate}
          </span>
          <Button
            size="sm"
            onClick={handleForceScan}
            disabled={isScanning}
            className="bg-[#0066FF] text-white hover:bg-[#0052cc]"
          >
            {isScanning ? (
              <>
                <Loader2 className="mr-1 size-3 animate-spin" />
                Escaneando...
              </>
            ) : (
              "Forcar Scan"
            )}
          </Button>
        </div>
      </div>
    );
  }

  // Normal state: CVEs found
  const lastScanDate = new Date(last_scan).toLocaleDateString("pt-BR");

  return (
    <div className="rounded-lg border border-[#334155] bg-[#1e293b] p-4">
      {/* Top row: icon + label + severity badges */}
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <ShieldAlert className={`size-4 ${iconColor}`} />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#94a3b8]">
          Vulnerabilidades (CVE)
        </span>
        <div className="flex gap-1.5">
          {severity_counts.critical > 0 && (
            <Badge variant="destructive" className="text-xs">
              {severity_counts.critical} criticos
            </Badge>
          )}
          {severity_counts.high > 0 && (
            <Badge className="bg-[#ef4444] text-xs text-white hover:bg-[#dc2626]">
              {severity_counts.high} altos
            </Badge>
          )}
          {severity_counts.medium > 0 && (
            <Badge className="bg-[#f59e0b] text-xs text-white hover:bg-[#d97706]">
              {severity_counts.medium} medios
            </Badge>
          )}
          {severity_counts.low > 0 && (
            <Badge className="bg-[#22c55e] text-xs text-white hover:bg-[#16a34a]">
              {severity_counts.low} baixos
            </Badge>
          )}
        </div>
      </div>

      {/* Technologies */}
      {technologies.length > 0 && (
        <div className="mb-3">
          <TechnologyBadges technologies={technologies} />
        </div>
      )}

      {/* CVE list */}
      <ScrollArea className="max-h-[320px]">
        <div className="flex flex-col">
          {findings.map((finding) => (
            <CveListItem key={finding.id} finding={finding} />
          ))}
        </div>
      </ScrollArea>

      {/* Footer */}
      <div className="mt-3 flex items-center justify-between">
        <span className="text-xs text-[#64748b]">
          Ultimo scan: {lastScanDate}
        </span>
        <Button
          size="sm"
          onClick={handleForceScan}
          disabled={isScanning}
          className="bg-[#0066FF] text-white hover:bg-[#0052cc]"
        >
          {isScanning ? (
            <>
              <Loader2 className="mr-1 size-3 animate-spin" />
              Escaneando...
            </>
          ) : (
            "Forcar Scan"
          )}
        </Button>
      </div>
    </div>
  );
}
