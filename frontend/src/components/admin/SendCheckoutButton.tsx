import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2, Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { sendCheckoutLink } from "@/api/admin";
import { ApiError } from "@/lib/api-client";

interface SendCheckoutButtonProps {
  clientId: number;
  clientEmail: string;
}

export function SendCheckoutButton({
  clientId,
  clientEmail,
}: SendCheckoutButtonProps) {
  const [open, setOpen] = useState(false);

  const mutation = useMutation({
    mutationFn: () => sendCheckoutLink(clientId),
    onSuccess: (data) => {
      toast.success(
        `Link de pagamento enviado para ${data.email} com sucesso.`,
      );
      setOpen(false);
    },
    onError: (error) => {
      const detail =
        error instanceof ApiError && error.message
          ? error.message
          : "Nao foi possivel enviar o link de pagamento.";
      toast.error(detail);
    },
  });

  return (
    <>
      <Button
        variant="outline"
        size="sm"
        onClick={() => setOpen(true)}
      >
        <Send className="size-4 mr-2" />
        Enviar Link
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Enviar Link de Pagamento</DialogTitle>
            <DialogDescription>
              Enviar link de pagamento para {clientEmail}?
            </DialogDescription>
          </DialogHeader>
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
            >
              {mutation.isPending ? (
                <Loader2 className="size-4 mr-2 animate-spin" />
              ) : (
                <Send className="size-4 mr-2" />
              )}
              Enviar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
