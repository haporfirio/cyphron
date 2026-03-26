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
      <DialogContent className="border-[rgba(140,160,220,0.07)] bg-[#0c1228] sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="text-white">Novo Relatorio</DialogTitle>
          <DialogDescription className="text-[#8fa3b8]">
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
              <SelectTrigger className="border-[rgba(140,160,220,0.07)] bg-[#0c1525] text-white">
                <SelectValue placeholder="Selecione um cliente" />
              </SelectTrigger>
              <SelectContent className="border-[rgba(140,160,220,0.07)] bg-[#0c1228]">
                {clients?.map((client) => (
                  <SelectItem
                    key={client.id}
                    value={String(client.id)}
                    className="text-white focus:bg-[#1a2540] focus:text-white"
                  >
                    {client.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex items-center justify-between rounded-lg border border-[rgba(140,160,220,0.07)] bg-[#0c1525] p-3">
            <div className="flex items-center gap-2">
              <Sparkles className="size-4 text-[#4d70ff]" />
              <div>
                <Label className="text-sm text-white">
                  Prefill com IA
                </Label>
                <p className="text-xs text-[#8fa3b8]">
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
            className="text-[#8fa3b8]"
          >
            Cancelar
          </Button>
          <Button
            onClick={handleSubmit}
            disabled={!selectedClientId || isCreating}
            className="bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90"
          >
            {isCreating ? "Gerando..." : "Criar Rascunho"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
