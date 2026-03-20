import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import type { ClientListItem } from "@/types";

interface DeleteConfirmDialogProps {
  client: ClientListItem | null;
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  isDeleting: boolean;
}

export function DeleteConfirmDialog({
  client,
  isOpen,
  onClose,
  onConfirm,
  isDeleting,
}: DeleteConfirmDialogProps) {
  const [confirmText, setConfirmText] = useState("");

  const nameMatches = client ? confirmText === client.name : false;

  function handleOpenChange(open: boolean) {
    if (!open) {
      setConfirmText("");
      onClose();
    }
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Remover Cliente</DialogTitle>
          <DialogDescription>
            Esta acao e irreversivel. Todos os dados associados a{" "}
            <span className="font-semibold text-[#e2e8f0]">
              {client?.name}
            </span>{" "}
            serao permanentemente removidos, incluindo dominios, endpoints e
            alertas.
          </DialogDescription>
        </DialogHeader>
        <div className="flex flex-col gap-2">
          <p className="text-sm text-[#94a3b8]">
            Digite &quot;{client?.name}&quot; para confirmar:
          </p>
          <Input
            placeholder="Nome do cliente"
            value={confirmText}
            onChange={(e) => setConfirmText(e.target.value)}
            autoFocus
          />
        </div>
        <DialogFooter>
          <Button variant="secondary" onClick={onClose}>
            Cancelar
          </Button>
          <Button
            variant="destructive"
            disabled={!nameMatches || isDeleting}
            onClick={onConfirm}
            className={
              nameMatches
                ? "bg-[#ef4444] text-white hover:bg-[#ef4444]/90"
                : ""
            }
          >
            {isDeleting ? "Removendo..." : "Remover Permanentemente"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
