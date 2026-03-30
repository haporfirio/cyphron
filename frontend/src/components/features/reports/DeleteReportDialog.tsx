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
      <DialogContent className="border-border bg-bg-card sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="text-text-primary">
            Excluir Relatório
          </DialogTitle>
          <DialogDescription className="text-text-secondary">
            Tem certeza que deseja excluir o relatório de{" "}
            <span className="font-medium text-text-primary">
              {report?.client_name}
            </span>
            ? Esta ação não pode ser desfeita.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button
            variant="ghost"
            onClick={onClose}
            disabled={isDeleting}
            className="text-text-secondary"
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
