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
      <DialogContent className="h-[85vh] max-w-4xl border-[#1a2844] bg-[#0D1630] p-0">
        <DialogHeader className="border-b border-[#1a2844] px-6 py-4">
          <DialogTitle className="text-white">
            Preview do Relatorio
          </DialogTitle>
        </DialogHeader>

        <div className="flex-1 overflow-hidden px-6">
          <iframe
            src={previewUrl}
            className="h-full w-full rounded-lg border border-[#1a2844] bg-white"
            title="Preview do Relatorio"
            style={{ minHeight: "calc(85vh - 140px)" }}
          />
        </div>

        <DialogFooter className="border-t border-[#1a2844] px-6 py-4">
          <Button
            variant="ghost"
            onClick={onClose}
            className="text-[#6b7a8d]"
          >
            Fechar
          </Button>
          <Button
            onClick={onDownloadPdf}
            className="bg-[#0066FF] text-white hover:bg-[#0066FF]/90"
          >
            <Download className="mr-1 size-4" />
            Exportar PDF
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
