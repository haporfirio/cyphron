import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { renewClientManually } from "@/api/admin";
import { ApiError } from "@/lib/api-client";

interface RenewSubscriptionButtonProps {
  clientId: number;
  clientEmail: string;
  currentPeriodEnd: string | null;
  onRenewed?: () => void;
}

function formatBR(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
}

export function RenewSubscriptionButton({
  clientId,
  clientEmail,
  currentPeriodEnd,
  onRenewed,
}: RenewSubscriptionButtonProps) {
  const [open, setOpen] = useState(false);

  const mutation = useMutation({
    mutationFn: () => renewClientManually(clientId),
    onSuccess: (data) => {
      const newDate = formatBR(data.current_period_end);
      toast.success(
        data.email_sent
          ? `Assinatura renovada até ${newDate}. E-mail enviado para ${data.email}.`
          : `Assinatura renovada até ${newDate}. E-mail ao cliente falhou — avise manualmente.`,
      );
      setOpen(false);
      onRenewed?.();
    },
    onError: (error) => {
      const detail =
        error instanceof ApiError && error.message
          ? error.message
          : "Não foi possível renovar a assinatura.";
      toast.error(detail);
    },
  });

  return (
    <>
      <Button
        variant="outline"
        size="sm"
        onClick={() => setOpen(true)}
        className="border-[#00C853]/30 text-[#00C853] hover:bg-[#00C853]/10 hover:text-[#00E676]"
      >
        <RefreshCw className="size-4 mr-2" />
        Renovar +30d
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Renovar assinatura manual (+30 dias)</DialogTitle>
            <DialogDescription>
              Use após receber um novo pagamento Pix do cliente {clientEmail}.
            </DialogDescription>
          </DialogHeader>

          <div className="text-[13px] text-[#94A3B8] space-y-1.5">
            <div className="flex justify-between">
              <span>Vencimento atual:</span>
              <span className="text-white font-medium">
                {formatBR(currentPeriodEnd)}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Novo vencimento:</span>
              <span className="text-[#00C853] font-medium">
                {formatBR(
                  (() => {
                    const now = new Date();
                    const anchor =
                      currentPeriodEnd && new Date(currentPeriodEnd) > now
                        ? new Date(currentPeriodEnd)
                        : now;
                    anchor.setDate(anchor.getDate() + 30);
                    return anchor.toISOString();
                  })(),
                )}
              </span>
            </div>
          </div>

          <p className="text-[12px] text-[#64748B] leading-relaxed">
            Nenhum e-mail de ativação é reenviado. A senha e conta do cliente
            permanecem intocadas — apenas a data de vencimento é estendida.
          </p>

          <DialogFooter className="gap-2 sm:gap-0">
            <Button
              variant="ghost"
              onClick={() => setOpen(false)}
              disabled={mutation.isPending}
            >
              Cancelar
            </Button>
            <Button
              onClick={() => mutation.mutate()}
              disabled={mutation.isPending}
              className="bg-[#00C853] text-[#001A00] hover:bg-[#00B548]"
            >
              {mutation.isPending ? (
                <Loader2 className="size-4 mr-2 animate-spin" />
              ) : (
                <RefreshCw className="size-4 mr-2" />
              )}
              Confirmar renovação
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
