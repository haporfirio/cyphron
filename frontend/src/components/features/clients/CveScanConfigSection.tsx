import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/lib/api-client";

interface CveScanConfigSectionProps {
  clientId: number;
}

interface CveInfo {
  findings: unknown[];
  technologies: unknown[];
  last_scan: string | null;
}

function triggerCveScan(clientId: number): Promise<void> {
  return apiClient<void>(`/api/monitors/cve/scan/${clientId}`, {
    method: "POST",
  });
}

function getCveInfo(clientId: number): Promise<CveInfo> {
  return apiClient<CveInfo>(`/api/monitors/cve/${clientId}`);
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
}: CveScanConfigSectionProps) {
  const queryClient = useQueryClient();

  const { data: cveInfo } = useQuery({
    queryKey: ["cve-info", clientId],
    queryFn: () => getCveInfo(clientId),
    staleTime: 30 * 1000,
  });

  const scanMutation = useMutation({
    mutationFn: () => triggerCveScan(clientId),
    onSuccess: () => {
      toast.success("Scan de CVE iniciado.");
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: ["cve-info", clientId] });
      }, 5000);
    },
    onError: () => {
      toast.error("Erro ao iniciar scan. Tente novamente.");
    },
  });

  const lastScan = cveInfo?.last_scan ?? null;

  return (
    <div className="border-t border-[#283d58] pt-6">
      <h3 className="text-[20px] font-semibold leading-tight text-white">
        Scan de Vulnerabilidades
      </h3>
      <p className="mt-1 text-sm text-[#8fa3b8]">
        O scan automático roda semanalmente. Você pode forçar um scan manual
        a qualquer momento.
      </p>

      <div className="mt-4 flex flex-col gap-2">
        <div className="flex flex-col gap-1 text-sm text-white">
          <span>
            <span className="text-[#8fa3b8]">Frequência:</span> Semanal
            (automático)
          </span>
          <span>
            <span className="text-[#8fa3b8]">Último scan:</span>{" "}
            {lastScan ? formatDate(lastScan) : "Nunca"}
          </span>
          <span>
            <span className="text-[#8fa3b8]">Próximo scan:</span>{" "}
            {getNextMonday()}
          </span>
        </div>

        <Button
          className="mt-2 w-fit bg-[#84FF00] text-white hover:bg-[#84FF00]/90"
          onClick={() => scanMutation.mutate()}
          disabled={scanMutation.isPending}
        >
          {scanMutation.isPending ? (
            <>
              <Loader2 className="size-4 animate-spin" />
              <span className="ml-1">Escaneando...</span>
            </>
          ) : (
            "Forçar Scan Agora"
          )}
        </Button>
      </div>
    </div>
  );
}
