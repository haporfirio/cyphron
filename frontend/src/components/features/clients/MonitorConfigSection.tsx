import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ChevronDown } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import { getMonitorConfig, updateMonitorConfig } from "@/api/monitors";
import type { MonitorConfigUpdate } from "@/types";

interface MonitorConfigSectionProps {
  clientId: number;
}

export function MonitorConfigSection({ clientId }: MonitorConfigSectionProps) {
  const [isOpen, setIsOpen] = useState(true);
  const queryClient = useQueryClient();

  const { data: config, isLoading } = useQuery({
    queryKey: ["monitor-config", clientId],
    queryFn: () => getMonitorConfig(clientId),
  });

  const mutation = useMutation({
    mutationFn: (data: MonitorConfigUpdate) => updateMonitorConfig(clientId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["monitor-config", clientId] });
      toast.success("Configurações de monitoramento atualizadas.");
    },
    onError: () => {
      toast.error("Erro ao salvar configurações. Tente novamente.");
    },
  });

  const [uptimeInterval, setUptimeInterval] = useState<string>("3");
  const [blacklistInterval, setBlacklistInterval] = useState<string>("60");
  const [telegramMuted, setTelegramMuted] = useState(false);

  // Sync state when config loads
  useEffect(() => {
    if (config) {
      setUptimeInterval(String(config.uptime_interval_minutes));
      setBlacklistInterval(String(config.blacklist_interval_minutes));
      setTelegramMuted(config.telegram_muted);
    }
  }, [config]);

  function handleSave() {
    mutation.mutate({
      uptime_interval_minutes: Number(uptimeInterval),
      blacklist_interval_minutes: Number(blacklistInterval),
      telegram_muted: telegramMuted,
    });
  }

  if (isLoading) {
    return (
      <div className="mt-6 border-t border-[rgba(140,160,220,0.07)] pt-6">
        <div className="animate-pulse space-y-4">
          <div className="h-5 w-64 rounded bg-[#1a2540]" />
          <div className="h-10 w-full rounded bg-[#1a2540]" />
          <div className="h-10 w-full rounded bg-[#1a2540]" />
        </div>
      </div>
    );
  }

  return (
    <div className="mt-6 border-t border-[rgba(140,160,220,0.07)] pt-6">
      <Collapsible open={isOpen} onOpenChange={setIsOpen}>
        <CollapsibleTrigger className="flex w-full items-center justify-between">
          <h3 className="text-xl font-semibold leading-tight text-white">
            Configurações de Monitoramento
          </h3>
          <ChevronDown
            className={`size-5 text-[#8fa3b8] transition-transform ${isOpen ? "rotate-180" : ""}`}
          />
        </CollapsibleTrigger>

        <CollapsibleContent>
          <p className="mt-2 text-sm text-[#8fa3b8]">
            Ajuste os intervalos de verificação e notificações para este cliente.
          </p>

          <div className="mt-4 flex flex-col gap-4">
            {/* Uptime interval */}
            <div className="flex flex-col gap-1.5">
              <Label>Intervalo de Uptime</Label>
              <Select value={uptimeInterval} onValueChange={setUptimeInterval}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="1">1 minuto</SelectItem>
                  <SelectItem value="2">2 minutos</SelectItem>
                  <SelectItem value="3">3 minutos (padrão)</SelectItem>
                  <SelectItem value="5">5 minutos</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* SSL/Domain check -- read-only */}
            <div className="flex flex-col gap-1.5">
              <Label>Verificação de SSL e Domínio</Label>
              <div className="rounded-md border border-[rgba(140,160,220,0.07)] bg-[#0c1525] px-3 py-2 text-sm text-[#8fa3b8]">
                Diária às 00:00 (Horário de Brasília)
              </div>
              <p className="text-xs text-[#8fa3b8]">
                Verificação automática executada uma vez por dia.
              </p>
            </div>

            {/* Blacklist interval */}
            <div className="flex flex-col gap-1.5">
              <Label>Intervalo de Blacklist</Label>
              <Select value={blacklistInterval} onValueChange={setBlacklistInterval}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="30">30 minutos</SelectItem>
                  <SelectItem value="60">1 hora (padrão)</SelectItem>
                  <SelectItem value="120">2 horas</SelectItem>
                  <SelectItem value="240">4 horas</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Telegram mute toggle */}
            <div className="flex items-center justify-between">
              <div>
                <Label>Silenciar Telegram</Label>
                <p className="text-xs text-[#8fa3b8]">
                  Desativa notificações Telegram para este cliente. Alertas continuam no dashboard.
                </p>
              </div>
              <Switch checked={telegramMuted} onCheckedChange={setTelegramMuted} />
            </div>

            {/* Save button */}
            <Button
              onClick={handleSave}
              disabled={mutation.isPending}
              className="w-full bg-[#00C853] text-white hover:bg-[#00C853]/90"
            >
              {mutation.isPending ? "Salvando..." : "Salvar Configurações"}
            </Button>
          </div>
        </CollapsibleContent>
      </Collapsible>
    </div>
  );
}
