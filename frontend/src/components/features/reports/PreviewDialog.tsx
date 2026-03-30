import { Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

interface PreviewDialogProps {
  isOpen: boolean;
  onClose: () => void;
  previewUrl: string;
  onDownloadPdf: () => void;
}

export function PreviewDialog({
  isOpen,
  onClose,
  previewUrl,
  onDownloadPdf,
}: PreviewDialogProps) {
  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="h-[85vh] max-w-4xl border-border bg-bg-card p-0">
        <DialogHeader className="border-b border-border px-6 py-4">
          <DialogTitle className="text-text-primary">
            Preview do Relatório
          </DialogTitle>
        </DialogHeader>

        <div className="flex-1 overflow-hidden px-6">
          <iframe
            src={previewUrl}
            className="h-full w-full rounded-lg border border-border bg-white"
            title="Preview do Relatório"
            style={{ minHeight: "calc(85vh - 140px)" }}
          />
        </div>

        <DialogFooter className="border-t border-border px-6 py-4">
          <Button
            variant="ghost"
            onClick={onClose}
            className="text-text-secondary"
          >
            Fechar
          </Button>
          <Button
            onClick={onDownloadPdf}
            className="bg-accent text-white hover:bg-accent/90"
          >
            <Download className="mr-1.5 size-4" />
            Exportar PDF
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
