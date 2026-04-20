import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { AlertTriangle, Loader2, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { activateClientManually } from "@/api/admin";
import { ApiError } from "@/lib/api-client";

interface ManualActivateButtonProps {
  clientId: number;
  clientEmail: string;
  onActivated?: () => void;
}

export function ManualActivateButton({
  clientId,
  clientEmail,
  onActivated,
}: ManualActivateButtonProps) {
  const [open, setOpen] = useState(false);

  const mutation = useMutation({
    mutationFn: () => activateClientManually(clientId),
    onSuccess: (data) => {
      if (data.invitation_created) {
        toast.success(
          data.email_sent
            ? `Cliente ativado. E-mail de ativação enviado para ${data.email}.`
            : `Cliente ativado, mas o e-mail de ativação não pôde ser enviado. Copie o link dos logs.`,
        );
      } else {
        toast.success(
          `Cliente ativado. Já existe um convite pendente para ${data.email}.`,
        );
      }
      setOpen(false);
      onActivated?.();
    },
    onError: (error) => {
      const detail =
        error instanceof ApiError && error.message
          ? error.message
          : "Não foi possível ativar o cliente.";
      toast.error(detail);
    },
  });

  return (
    <>
      <Button
        variant="outline"
        size="sm"
        onClick={() => setOpen(true)}
        className="border-[#84FF00]/30 text-[#84FF00] hover:bg-[#84FF00]/10 hover:text-[#A3FF3D]"
      >
        <Zap className="size-4 mr-2" />
        Ativar sem Stripe
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Ativar cliente sem cobrança Stripe</DialogTitle>
            <DialogDescription>
              Use esta opção apenas quando o pagamento foi recebido fora da
              plataforma (Pix, boleto, transferência).
            </DialogDescription>
          </DialogHeader>

          <div className="rounded-md border border-amber-500/25 bg-amber-500/5 p-3 text-[13px] text-amber-200 flex gap-2">
            <AlertTriangle className="size-4 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="font-medium">Atenção</p>
              <p className="text-amber-200/80 leading-relaxed">
                A assinatura ficará ativa por <strong>30 dias</strong> sem
                vinculação com o Stripe. Você é responsável por renovar ou
                migrar para pagamento automático antes do vencimento.
              </p>
            </div>
          </div>

          <div className="text-[13px] text-[#94A3B8] space-y-1.5">
            <p>O que vai acontecer:</p>
            <ul className="list-disc pl-5 space-y-0.5">
              <li>Assinatura marcada como ativa (30 dias)</li>
              <li>Conta criada no Supabase Auth para <strong>{clientEmail}</strong></li>
              <li>E-mail com link de ativação enviado ao cliente</li>
            </ul>
          </div>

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
              className="bg-[#84FF00] text-[#0A1500] hover:bg-[#6BCC00]"
            >
              {mutation.isPending ? (
                <Loader2 className="size-4 mr-2 animate-spin" />
              ) : (
                <Zap className="size-4 mr-2" />
              )}
              Confirmar ativação
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
