import { useState, useEffect, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { ShieldAlert, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import type { CveData } from "@/types";
import { triggerCveScan, getCveScanStatus } from "@/api/dashboard";
import { CveListItem } from "./CveListItem";
import { TechnologyBadges } from "./TechnologyBadges";

interface CveMonitorBlockProps {
  cveData?: CveData;
  clientId: number;
}

/** Cooldown in ms after triggering a scan before the button re-enables. */
const SCAN_COOLDOWN_MS = 60_000;
/** Polling interval in ms to check scan completion. */
const POLL_INTERVAL_MS = 10_000;

function getHighestSeverityColor(counts: CveData["summary"]): string {
  if (counts.critical > 0) return "text-[#E24B4A]";
  if (counts.high > 0) return "text-[#E24B4A]";
  if (counts.medium > 0) return "text-[#EF9F27]";
  if (counts.low > 0) return "text-[#5DCAA5]";
  return "text-[#5DCAA5]";
}

export function CveMonitorBlock({ cveData, clientId }: CveMonitorBlockProps) {
  const [isScanning, setIsScanning] = useState(false);
  const [cooldown, setCooldown] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const queryClient = useQueryClient();

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  const startPolling = useCallback(() => {
    stopPolling();
    pollRef.current = setInterval(async () => {
      try {
        const { scanning } = await getCveScanStatus(clientId);
        if (!scanning) {
          stopPolling();
          setIsScanning(false);
          queryClient.invalidateQueries({ queryKey: ["dashboard"] });
          toast.success("Scan de CVE concluido. Dados atualizados.");
        }
      } catch {
        // Silently retry on next interval
      }
    }, POLL_INTERVAL_MS);
  }, [clientId, queryClient, stopPolling]);

  useEffect(() => {
    return () => stopPolling();
  }, [stopPolling]);

  async function handleForceScan() {
    setIsScanning(true);
    setCooldown(true);
    try {
      await triggerCveScan(clientId);
      toast.success("Scan de CVE iniciado. Resultados em alguns minutos.");
      startPolling();
    } catch (err: unknown) {
      const status = err instanceof Error && "status" in err ? (err as { status: number }).status : undefined;
      if (status === 409) {
        toast.info("Scan ja esta em andamento para este cliente.");
        setIsScanning(true);
        startPolling();
      } else {
        toast.error("Erro ao iniciar scan de CVE.");
        setIsScanning(false);
      }
    } finally {
      setTimeout(() => setCooldown(false), SCAN_COOLDOWN_MS);
    }
  }

  const scanDisabled = isScanning || cooldown;

  const scanButton = (
    <Button
      size="sm"
      onClick={handleForceScan}
      disabled={scanDisabled}
      className="bg-[#0066FF] text-white hover:bg-[#0052cc]"
    >
      {isScanning ? (
        <>
          <Loader2 className="mr-1 size-3 animate-spin" />
          Escaneando...
        </>
      ) : cooldown ? (
        "Aguarde..."
      ) : (
        "Forcar Scan"
      )}
    </Button>
  );

  // Empty state: no scan ever run
  if (!cveData || !cveData.last_scan) {
    return (
      <div className="rounded-lg border border-[#283d58] bg-[#141f35] p-4">
        <div className="mb-2 flex items-center gap-2">
          <ShieldAlert className="size-4 text-[#6a8099]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
            Vulnerabilidades (CVE)
          </span>
        </div>
        <p className="text-sm text-[#8fa3b8]">Aguardando primeiro scan</p>
        <p className="mt-1 text-xs text-[#6a8099]">
          O scan semanal sera executado automaticamente.
        </p>
        <div className="mt-3">{scanButton}</div>
      </div>
    );
  }

  const { summary: severity_counts, findings, technologies, last_scan } = cveData;
  const iconColor = getHighestSeverityColor(severity_counts);
  const totalCves = findings.length;

  // Clean state: scan done but no CVEs
  if (totalCves === 0) {
    const lastScanDate = new Date(last_scan).toLocaleDateString("pt-BR");

    return (
      <div className="rounded-lg border border-[#283d58] bg-[#141f35] p-4">
        <div className="mb-2 flex items-center gap-2">
          <ShieldAlert className="size-4 text-[#5DCAA5]" />
          <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
            Vulnerabilidades (CVE)
          </span>
        </div>
        {technologies.length > 0 && (
          <div className="mb-3">
            <TechnologyBadges technologies={technologies} />
          </div>
        )}
        <p className="text-sm text-[#5DCAA5]">Nenhuma vulnerabilidade detectada</p>
        <p className="mt-1 text-xs text-[#6a8099]">
          Ultimo scan em {lastScanDate}. Proximo scan automatico.
        </p>
        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-[#6a8099]">
            Ultimo scan: {lastScanDate}
          </span>
          {scanButton}
        </div>
      </div>
    );
  }

  // Normal state: CVEs found
  const lastScanDate = new Date(last_scan).toLocaleDateString("pt-BR");

  return (
    <div className="rounded-lg border border-[#283d58] bg-[#141f35] p-4">
      {/* Top row: icon + label + severity badges */}
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <ShieldAlert className={`size-4 ${iconColor}`} />
        <span className="text-xs font-normal uppercase tracking-[0.05em] text-[#8fa3b8]">
          Vulnerabilidades (CVE)
        </span>
        <div className="flex gap-1.5">
          {severity_counts.critical > 0 && (
            <Badge variant="destructive" className="text-xs">
              {severity_counts.critical} criticos
            </Badge>
          )}
          {severity_counts.high > 0 && (
            <Badge className="bg-[#E24B4A] text-xs text-white hover:bg-[#dc2626]">
              {severity_counts.high} altos
            </Badge>
          )}
          {severity_counts.medium > 0 && (
            <Badge className="bg-[#EF9F27] text-xs text-white hover:bg-[#d97706]">
              {severity_counts.medium} medios
            </Badge>
          )}
          {severity_counts.low > 0 && (
            <Badge className="bg-[#5DCAA5] text-xs text-white hover:bg-[#16a34a]">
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

      {/* CVE list — fixed height container for proper ScrollArea overflow */}
      <div className="h-[320px]">
        <ScrollArea className="h-full">
          <div className="flex flex-col">
            {findings.map((finding) => (
              <CveListItem key={finding.id} finding={finding} />
            ))}
          </div>
        </ScrollArea>
      </div>

      {/* Footer */}
      <div className="mt-3 flex items-center justify-between">
        <span className="text-xs text-[#6a8099]">
          Ultimo scan: {lastScanDate}
        </span>
        {scanButton}
      </div>
    </div>
  );
}
