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
      <DialogContent className="border-[#1a2844] bg-[#0D1630] sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="text-white">Novo Relatorio</DialogTitle>
          <DialogDescription className="text-[#6b7a8d]">
            Selecione o cliente e configure as opcoes do relatorio.
          </DialogDescription>
        </DialogHeader>

        <div className="flex flex-col gap-4 py-4">
          <div className="flex flex-col gap-2">
            <Label className="text-white">Cliente</Label>
            <Select
              value={selectedClientId}
              onValueChange={setSelectedClientId}
            >
              <SelectTrigger className="border-[#1a2844] bg-[#0A1024] text-white">
                <SelectValue placeholder="Selecione um cliente" />
              </SelectTrigger>
              <SelectContent className="border-[#1a2844] bg-[#0D1630]">
                {clients?.map((client) => (
                  <SelectItem
                    key={client.id}
                    value={String(client.id)}
                    className="text-white focus:bg-[#1a2844] focus:text-white"
                  >
                    {client.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-[#1a2844] bg-[#0A1024] p-3">
            <div className="flex items-center gap-2">
              <Sparkles className="size-4 text-[#0066FF]" />
              <div>
                <Label className="text-sm text-white">
                  Prefill com IA
                </Label>
                <p className="text-xs text-[#6b7a8d]">
                  Gera textos automaticos para resumo e recomendacoes
                </p>
              </div>
            </div>
            <Switch
              checked={aiPrefill}
              onCheckedChange={setAiPrefill}
            />
          </div>
        </div>

        <DialogFooter>
          <Button
            variant="ghost"
            onClick={onClose}
            disabled={isCreating}
            className="text-[#6b7a8d]"
          >
            Cancelar
          </Button>
          <Button
            onClick={handleSubmit}
            disabled={!selectedClientId || isCreating}
            className="bg-[#0066FF] text-white hover:bg-[#0066FF]/90"
          >
            {isCreating ? "Gerando..." : "Criar Rascunho"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
