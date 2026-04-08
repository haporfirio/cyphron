import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Eye, EyeOff, Copy, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { apiClient } from "@/lib/api-client";

interface ApiKeySectionProps {
  clientId: number;
  apiKey: string | null;
  onApiKeyChange: (key: string) => void;
}

function generateApiKey(clientId: number): Promise<{ api_key: string }> {
  return apiClient<{ api_key: string }>(`/api/clients/${clientId}/api-key`, {
    method: "POST",
  });
}

function regenerateApiKey(clientId: number): Promise<{ api_key: string }> {
  return apiClient<{ api_key: string }>(`/api/clients/${clientId}/api-key/regenerate`, {
    method: "POST",
  });
}

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8080";

export function ApiKeySection({ clientId, apiKey, onApiKeyChange }: ApiKeySectionProps) {
  const [showKey, setShowKey] = useState(false);
  const [regenDialogOpen, setRegenDialogOpen] = useState(false);

  const generateMutation = useMutation({
    mutationFn: () => generateApiKey(clientId),
    onSuccess: (data) => {
      onApiKeyChange(data.api_key);
      toast.success("Chave de API gerada com sucesso.");
    },
    onError: () => {
      toast.error("Erro ao gerar chave. Tente novamente.");
    },
  });

  const regenerateMutation = useMutation({
    mutationFn: () => regenerateApiKey(clientId),
    onSuccess: (data) => {
      onApiKeyChange(data.api_key);
      setRegenDialogOpen(false);
      toast.success("Nova chave gerada. Atualize a configuracao do cliente.");
    },
    onError: () => {
      toast.error("Erro ao regenerar chave. Tente novamente.");
    },
  });

  function handleCopy() {
    if (apiKey) {
      navigator.clipboard.writeText(apiKey);
      toast.success("Chave copiada para a area de transferencia.");
    }
  }

  const maskedKey = apiKey ? "\u2022".repeat(32) : "";

  return (
    <div className="border-t border-[rgba(140,160,220,0.07)] pt-6">
      <h3 className="text-[20px] font-semibold leading-tight text-white">
        Ingestao de Logs
      </h3>
      <p className="mt-1 text-sm text-[#8fa3b8]">
        Configure o envio automatico de logs para este cliente.
      </p>

      <div className="mt-4">
        {!apiKey ? (
          <Button
            type="button"
            className="bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90"
            onClick={() => generateMutation.mutate()}
            disabled={generateMutation.isPending}
          >
            {generateMutation.isPending ? "Gerando..." : "Gerar Chave"}
          </Button>
        ) : (
          <div className="flex flex-col gap-4">
            {/* API Key display */}
            <div className="flex items-center gap-2">
              <code className="flex-1 rounded border border-[rgba(140,160,220,0.07)] bg-[#0f172a] px-3 py-2 font-mono text-sm text-white">
                {showKey ? apiKey : maskedKey}
              </code>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setShowKey(!showKey)}
                aria-label={showKey ? "Ocultar chave" : "Mostrar chave"}
              >
                {showKey ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                <span className="ml-1">{showKey ? "Ocultar" : "Mostrar"}</span>
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleCopy}
                className="border-[#4d70ff] text-[#4d70ff] hover:bg-[#4d70ff]/10"
              >
                <Copy className="size-4" />
                <span className="ml-1">Copiar</span>
              </Button>
              <Dialog open={regenDialogOpen} onOpenChange={setRegenDialogOpen}>
                <DialogTrigger asChild>
                  <Button type="button" variant="destructive" size="sm">
                    <RefreshCw className="size-4" />
                    <span className="ml-1">Regenerar Chave</span>
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Regenerar Chave de API</DialogTitle>
                    <DialogDescription>
                      A chave atual sera invalidada imediatamente. Sera necessario atualizar a configuracao do rsyslog/filebeat do cliente.
                    </DialogDescription>
                  </DialogHeader>
                  <DialogFooter>
                    <Button
                      variant="secondary"
                      onClick={() => setRegenDialogOpen(false)}
                    >
                      Cancelar
                    </Button>
                    <Button
                      variant="destructive"
                      onClick={() => regenerateMutation.mutate()}
                      disabled={regenerateMutation.isPending}
                    >
                      {regenerateMutation.isPending ? "Regenerando..." : "Regenerar"}
                    </Button>
                  </DialogFooter>
                </DialogContent>
              </Dialog>
            </div>

            {/* Setup instructions */}
            <div className="flex flex-col gap-2">
              <h4 className="text-sm font-semibold text-white">
                Configuracao do Envio
              </h4>
              <p className="text-sm text-[#8fa3b8]">
                Configure o rsyslog ou filebeat do cliente para enviar logs via HTTP POST para:
              </p>
              <div className="rounded border border-[rgba(140,160,220,0.07)] bg-[#0f172a] p-4 font-mono text-sm leading-relaxed text-white">
                <div>POST {API_BASE}/api/logs/ingest</div>
                <div>Header: X-Api-Key: {apiKey}</div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
