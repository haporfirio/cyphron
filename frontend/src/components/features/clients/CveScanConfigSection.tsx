import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/lib/api-client";

interface CveScanConfigSectionProps {
  clientId: number;
  lastScan: string | null;
  cveEnabled: boolean;
}

function triggerCveScan(clientId: number): Promise<void> {
  return apiClient<void>(`/api/clients/${clientId}/cve/scan`, {
    method: "POST",
  });
}

function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getNextMonday(): string {
  const now = new Date();
  const dayOfWeek = now.getDay();
  const daysUntilMonday = dayOfWeek === 0 ? 1 : 8 - dayOfWeek;
  const nextMonday = new Date(now);
  nextMonday.setDate(now.getDate() + daysUntilMonday);
  return nextMonday.toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

export function CveScanConfigSection({
  clientId,
  lastScan,
}: CveScanConfigSectionProps) {
  const scanMutation = useMutation({
    mutationFn: () => triggerCveScan(clientId),
    onSuccess: () => {
      toast.success("Scan de CVE iniciado.");
    },
    onError: () => {
      toast.error("Erro ao iniciar scan. Tente novamente.");
    },
  });

  return (
    <div className="border-t border-[#334155] pt-6">
      <h3 className="text-[20px] font-semibold leading-tight text-[#e2e8f0]">
        Scan de Vulnerabilidades
      </h3>
      <p className="mt-1 text-sm text-[#94a3b8]">
        O scan automatico roda semanalmente. Voce pode forcar um scan manual a
        qualquer momento.
      </p>

      <div className="mt-4 flex flex-col gap-2">
        <div className="flex flex-col gap-1 text-sm text-[#e2e8f0]">
          <span>
            <span className="text-[#94a3b8]">Frequencia:</span> Semanal
            (automatico)
          </span>
          <span>
            <span className="text-[#94a3b8]">Ultimo scan:</span>{" "}
            {lastScan ? formatDate(lastScan) : "Nunca"}
          </span>
          <span>
            <span className="text-[#94a3b8]">Proximo scan:</span>{" "}
            {getNextMonday()}
          </span>
        </div>

        <Button
          className="mt-2 w-fit bg-[#0066FF] text-white hover:bg-[#0066FF]/90"
          onClick={() => scanMutation.mutate()}
          disabled={scanMutation.isPending}
        >
          {scanMutation.isPending ? (
            <>
              <Loader2 className="size-4 animate-spin" />
              <span className="ml-1">Escaneando...</span>
            </>
          ) : (
            "Forcar Scan Agora"
          )}
        </Button>
      </div>
    </div>
  );
}
