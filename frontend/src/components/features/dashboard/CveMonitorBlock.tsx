import { useState, useEffect, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { ShieldAlert, Loader2, ChevronDown } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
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
  if (counts.critical > 0) return "text-[#f03c3c]";
  if (counts.high > 0) return "text-[#f5a31a]";
  if (counts.medium > 0) return "text-[#f5a31a]";
  if (counts.low > 0) return "text-[#1dc87a]";
  return "text-[#1dc87a]";
}

export function CveMonitorBlock({ cveData, clientId }: CveMonitorBlockProps) {
  const [isScanning, setIsScanning] = useState(false);
  const [cooldown, setCooldown] = useState(false);
  const [expanded, setExpanded] = useState(false);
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
      className="bg-[#4d70ff] text-white hover:bg-[#3a5ae0]"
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
      <div className="rounded-lg p-4" style={{ background: "#090d1f", border: "1px solid rgba(140,160,220,0.07)" }}>
        <div className="mb-2 flex items-center gap-2">
          <ShieldAlert className="size-4 text-[#6a8099]" />
          <span className="uppercase text-[#8fa3b8]" style={{ fontSize: "10px", fontWeight: 700, letterSpacing: "0.1em", opacity: 0.45 }}>
            Vulnerabilidades (CVE)
          </span>
        </div>
        <p className="text-sm text-[#8fa3b8]">Aguardando primeiro scan</p>
        <p className="mt-1 text-xs text-[#6a8099]">
          O scan semanal será executado automaticamente.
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
      <div className="rounded-lg p-4" style={{ background: "#090d1f", border: "1px solid rgba(140,160,220,0.07)" }}>
        <div className="mb-2 flex items-center gap-2">
          <ShieldAlert className="size-4 text-[#1dc87a]" />
          <span className="uppercase text-[#8fa3b8]" style={{ fontSize: "10px", fontWeight: 700, letterSpacing: "0.1em", opacity: 0.45 }}>
            Vulnerabilidades (CVE)
          </span>
        </div>
        {technologies.length > 0 && (
          <div className="mb-3">
            <TechnologyBadges technologies={technologies} />
          </div>
        )}
        <p className="text-sm text-[#1dc87a]">Nenhuma vulnerabilidade detectada</p>
        <p className="mt-1 text-xs text-[#6a8099]">
          Último scan em {lastScanDate}. Próximo scan automático.
        </p>
        <div className="mt-3 flex items-center justify-between">
          <span className="text-xs text-[#6a8099]">
            Último scan: {lastScanDate}
          </span>
          {scanButton}
        </div>
      </div>
    );
  }

  // Normal state: CVEs found
  const lastScanDate = new Date(last_scan).toLocaleDateString("pt-BR");

  return (
    <div className="rounded-lg p-4" style={{ background: "#090d1f", border: "1px solid rgba(140,160,220,0.07)" }}>
      {/* Top row: icon + label + severity badges + toggle */}
      <button
        type="button"
        onClick={() => setExpanded(!expanded)}
        className="flex w-full flex-wrap items-center gap-2 text-left"
      >
        <ShieldAlert className={`size-4 ${iconColor}`} />
        <span className="uppercase text-[#8fa3b8]" style={{ fontSize: "10px", fontWeight: 700, letterSpacing: "0.1em", opacity: 0.45 }}>
          Vulnerabilidades (CVE)
        </span>
        <div className="flex gap-1.5">
          {severity_counts.critical > 0 && (
            <span className="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-semibold" style={{ background: "rgba(220,38,38,0.16)", color: "#fca5a5", border: "1px solid rgba(220,38,38,0.32)" }}>
              {severity_counts.critical} críticos
            </span>
          )}
          {severity_counts.high > 0 && (
            <span className="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-semibold" style={{ background: "rgba(234,88,12,0.14)", color: "#fdba74", border: "1px solid rgba(234,88,12,0.28)" }}>
              {severity_counts.high} altos
            </span>
          )}
          {severity_counts.medium > 0 && (
            <span className="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-semibold" style={{ background: "rgba(202,138,4,0.14)", color: "#fde047", border: "1px solid rgba(202,138,4,0.28)" }}>
              {severity_counts.medium} médios
            </span>
          )}
          {severity_counts.low > 0 && (
            <span className="inline-flex items-center rounded px-1.5 py-0.5 text-xs font-semibold" style={{ background: "rgba(71,85,105,0.28)", color: "#94a3b8", border: "1px solid rgba(71,85,105,0.45)" }}>
              {severity_counts.low} baixos
            </span>
          )}
        </div>
        <ChevronDown className={`ml-auto size-4 text-[#6a8099] transition-transform ${expanded ? "rotate-180" : ""}`} />
      </button>

      {/* Technologies */}
      {technologies.length > 0 && (
        <div className="mt-3">
          <TechnologyBadges technologies={technologies} />
        </div>
      )}

      {expanded && (
        <div className="mt-3 h-[320px]">
          <ScrollArea className="h-full">
            <div className="flex flex-col">
              {findings.map((finding) => (
                <CveListItem key={finding.id} finding={finding} />
              ))}
            </div>
          </ScrollArea>
        </div>
      )}

      {/* Footer */}
      <div className="mt-3 flex items-center justify-between">
        <span className="text-xs text-[#6a8099]">
          Último scan: {lastScanDate}
        </span>
        {scanButton}
      </div>
    </div>
  );
}
