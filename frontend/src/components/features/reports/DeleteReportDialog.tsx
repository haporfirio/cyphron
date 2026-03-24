import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import type { ReportListItem } from "@/types";

interface DeleteReportDialogProps {
  report: ReportListItem | null;
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  isDeleting: boolean;
}

export function DeleteReportDialog({
  report,
  isOpen,
  onClose,
  onConfirm,
  isDeleting,
}: DeleteReportDialogProps) {
  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="border-[#1a2844] bg-[#0D1630] sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="text-white">
            Excluir Relatorio
          </DialogTitle>
          <DialogDescription className="text-[#6b7a8d]">
            Tem certeza que deseja excluir o relatorio de{" "}
            <span className="font-medium text-white">
              {report?.client_name}
            </span>
            ? Esta acao nao pode ser desfeita.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button
            variant="ghost"
            onClick={onClose}
            disabled={isDeleting}
            className="text-[#6b7a8d]"
          >
            Cancelar
          </Button>
          <Button
            variant="destructive"
            onClick={onConfirm}
            disabled={isDeleting}
          >
            {isDeleting ? "Excluindo..." : "Excluir"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
