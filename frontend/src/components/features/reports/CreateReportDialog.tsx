import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { listClients } from "@/api/clients";
import { Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface CreateReportDialogProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (clientId: number, aiPrefill: boolean) => void;
  isCreating: boolean;
}

export function CreateReportDialog({
  isOpen,
  onClose,
  onSubmit,
  isCreating,
}: CreateReportDialogProps) {
  const [selectedClientId, setSelectedClientId] = useState<string>("");
  const [aiPrefill, setAiPrefill] = useState(false);

  const { data: clients } = useQuery({
    queryKey: ["clients"],
    queryFn: listClients,
    enabled: isOpen,
  });

  function handleSubmit() {
    if (!selectedClientId) return;
    onSubmit(Number(selectedClientId), aiPrefill);
  }

  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="border-border bg-bg-card sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="text-text-primary">
            Novo Relatório
          </DialogTitle>
          <DialogDescription className="text-text-secondary">
            Selecione o cliente e configure as opções do relatório.
          </DialogDescription>
        </DialogHeader>

        <div className="flex flex-col gap-4 py-4">
          <div className="flex flex-col gap-2">
            <Label className="text-text-primary">Cliente</Label>
            <Select
              value={selectedClientId}
              onValueChange={setSelectedClientId}
            >
              <SelectTrigger className="border-border bg-bg-surface text-text-primary">
                <SelectValue placeholder="Selecione um cliente" />
              </SelectTrigger>
              <SelectContent className="border-border bg-bg-surface">
                {clients?.map((client) => (
                  <SelectItem
                    key={client.id}
                    value={String(client.id)}
                    className="hover:bg-bg-hover"
                  >
                    {client.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-center justify-between rounded-xl border border-border bg-bg-surface p-3">
            <div className="flex items-center gap-2">
              <Sparkles className="size-4 text-accent" />
              <div>
                <Label className="text-sm text-text-primary">
                  Prefill com IA
                </Label>
                <p className="text-xs text-text-secondary">
                  Gera textos automáticos para resumo e recomendações
                </p>
              </div>
            </div>
            <Switch checked={aiPrefill} onCheckedChange={setAiPrefill} />
          </div>
        </div>

        <DialogFooter>
          <Button
            variant="ghost"
            onClick={onClose}
            disabled={isCreating}
            className="text-text-secondary"
          >
            Cancelar
          </Button>
          <Button
            onClick={handleSubmit}
            disabled={!selectedClientId || isCreating}
            className="bg-accent text-white hover:bg-accent/90"
          >
            {isCreating ? "Gerando..." : "Criar Rascunho"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
