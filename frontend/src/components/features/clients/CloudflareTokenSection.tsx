import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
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

interface CloudflareTokenSectionProps {
  clientId: number;
  hasToken: boolean;
  onTokenChange: (hasToken: boolean) => void;
}

function validateCfToken(
  clientId: number,
  token: string,
): Promise<{ valid: boolean }> {
  return apiClient<{ valid: boolean }>(
    `/api/clients/${clientId}/cloudflare/validate`,
    {
      method: "POST",
      body: JSON.stringify({ token }),
    },
  );
}

function removeCfToken(clientId: number): Promise<void> {
  return apiClient<void>(`/api/clients/${clientId}/cloudflare/token`, {
    method: "DELETE",
  });
}

export function CloudflareTokenSection({
  clientId,
  hasToken,
  onTokenChange,
}: CloudflareTokenSectionProps) {
  const [tokenInput, setTokenInput] = useState("");
  const [validationError, setValidationError] = useState("");
  const [removeDialogOpen, setRemoveDialogOpen] = useState(false);

  const validateMutation = useMutation({
    mutationFn: () => validateCfToken(clientId, tokenInput),
    onSuccess: (data) => {
      if (data.valid) {
        onTokenChange(true);
        setTokenInput("");
        setValidationError("");
        toast.success(
          "Token valido. Dados do Cloudflare serao exibidos no dashboard.",
        );
      } else {
        setValidationError(
          "Token invalido ou sem permissoes suficientes.",
        );
      }
    },
    onError: () => {
      setValidationError(
        "Token invalido ou sem permissoes suficientes.",
      );
    },
  });

  const removeMutation = useMutation({
    mutationFn: () => removeCfToken(clientId),
    onSuccess: () => {
      onTokenChange(false);
      setRemoveDialogOpen(false);
      toast.success("Token do Cloudflare removido.");
    },
    onError: () => {
      toast.error("Erro ao remover token. Tente novamente.");
    },
  });

  return (
    <div className="border-t border-[#334155] pt-6">
      <h3 className="text-[20px] font-semibold leading-tight text-[#e2e8f0]">
        Integracao Cloudflare
      </h3>
      <p className="mt-1 text-sm text-[#94a3b8]">
        Token de API read-only do Cloudflare para monitoramento de seguranca.
      </p>

      <div className="mt-4">
        {!hasToken ? (
          <div className="flex flex-col gap-3">
            <Input
              placeholder="Ex: YQSn-xxx..."
              value={tokenInput}
              onChange={(e) => {
                setTokenInput(e.target.value);
                setValidationError("");
              }}
            />
            <p className="text-xs text-[#94a3b8]">
              Permissoes necessarias: Zone:Read, Zone.Analytics:Read,
              Zone.Firewall Services:Read
            </p>
            {validationError && (
              <p className="text-sm text-[#ef4444]">{validationError}</p>
            )}
            <Button
              className="w-fit bg-[#0066FF] text-white hover:bg-[#0066FF]/90"
              onClick={() => validateMutation.mutate()}
              disabled={!tokenInput.trim() || validateMutation.isPending}
            >
              {validateMutation.isPending ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  <span className="ml-1">Validando...</span>
                </>
              ) : (
                "Validar Token"
              )}
            </Button>
          </div>
        ) : (
          <div className="flex items-center gap-3">
            <Badge className="border-transparent bg-[#22c55e] text-white hover:bg-[#22c55e]/90">
              Conectado -- Dados sendo coletados
            </Badge>
            <Dialog open={removeDialogOpen} onOpenChange={setRemoveDialogOpen}>
              <DialogTrigger asChild>
                <Button variant="destructive" size="sm">
                  Remover Token
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Remover Token do Cloudflare</DialogTitle>
                  <DialogDescription>
                    Os dados do Cloudflare deixarao de ser exibidos no dashboard
                    deste cliente.
                  </DialogDescription>
                </DialogHeader>
                <DialogFooter>
                  <Button
                    variant="secondary"
                    onClick={() => setRemoveDialogOpen(false)}
                  >
                    Cancelar
                  </Button>
                  <Button
                    variant="destructive"
                    onClick={() => removeMutation.mutate()}
                    disabled={removeMutation.isPending}
                  >
                    {removeMutation.isPending ? "Removendo..." : "Remover"}
                  </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </div>
        )}
      </div>
    </div>
  );
}
