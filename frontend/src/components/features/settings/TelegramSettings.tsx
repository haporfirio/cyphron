import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Card, CardContent } from "@/components/ui/card";
import { getOperatorSettings, updateOperatorSettings, testTelegram } from "@/api/settings";

export function TelegramSettings() {
  const queryClient = useQueryClient();

  const { data: settings, isLoading } = useQuery({
    queryKey: ["operator-settings"],
    queryFn: getOperatorSettings,
  });

  const [chatId, setChatId] = useState("");
  const [enabled, setEnabled] = useState(false);
  const [chatIdError, setChatIdError] = useState("");

  useEffect(() => {
    if (settings) {
      setChatId(settings.telegram_chat_id ?? "");
      setEnabled(settings.telegram_enabled);
    }
  }, [settings]);

  const saveMutation = useMutation({
    mutationFn: () => updateOperatorSettings({
      telegram_chat_id: chatId || null,
      telegram_enabled: enabled,
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["operator-settings"] });
      toast.success("Configuracao salva.");
    },
    onError: () => {
      toast.error("Erro ao salvar configuracao.");
    },
  });

  const testMutation = useMutation({
    mutationFn: () => testTelegram(chatId),
    onSuccess: (data) => {
      if (data.success) {
        toast.success("Mensagem de teste enviada! Verifique seu Telegram.");
      } else {
        toast.error("Falha ao enviar mensagem. Verifique o Chat ID.");
      }
    },
    onError: () => {
      toast.error("Falha ao enviar mensagem. Verifique o Chat ID.");
    },
  });

  function validateChatId(value: string): boolean {
    if (value && !/^\d+$/.test(value)) {
      setChatIdError("Chat ID deve conter apenas numeros.");
      return false;
    }
    setChatIdError("");
    return true;
  }

  function handleSave() {
    if (!validateChatId(chatId)) return;
    saveMutation.mutate();
  }

  function handleTest() {
    if (!chatId) {
      setChatIdError("Informe o Chat ID para testar.");
      return;
    }
    if (!validateChatId(chatId)) return;
    testMutation.mutate();
  }

  if (isLoading) {
    return (
      <Card className="border-[rgba(140,160,220,0.07)] bg-[#0c1228]">
        <CardContent className="p-6">
          <div className="animate-pulse space-y-4">
            <div className="h-6 w-48 rounded bg-[#1a2540]" />
            <div className="h-20 w-full rounded bg-[#1a2540]" />
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-[rgba(140,160,220,0.07)] bg-[#0c1228]">
      <CardContent className="p-6">
        <h2 className="text-xl font-semibold text-white">
          Notificacoes Telegram
        </h2>
        <p className="mt-2 text-sm text-[#8fa3b8]">
          Para receber alertas no Telegram, envie /start para @CyphronBot e informe o Chat ID abaixo.
        </p>

        <div className="mt-6 flex flex-col gap-4">
          {/* Chat ID input */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="chat-id">Chat ID do Telegram</Label>
            <Input
              id="chat-id"
              placeholder="Ex: 123456789"
              value={chatId}
              onChange={(e) => {
                setChatId(e.target.value);
                validateChatId(e.target.value);
              }}
              className={chatIdError ? "border-[#f03c3c]" : ""}
            />
            {chatIdError && (
              <p className="text-xs text-[#f03c3c]">{chatIdError}</p>
            )}
            <p className="text-xs text-[#8fa3b8]">
              Envie /start para @CyphronBot para obter seu Chat ID.
            </p>
          </div>

          {/* Enable/disable toggle */}
          <div className="flex items-center justify-between">
            <Label>
              {enabled ? "Notificacoes ativas" : "Notificacoes desativadas"}
            </Label>
            <Switch checked={enabled} onCheckedChange={setEnabled} />
          </div>

          {/* Action buttons */}
          <div className="flex gap-3">
            <Button
              onClick={handleSave}
              disabled={saveMutation.isPending}
              className="flex-1 bg-[#4d70ff] text-white hover:bg-[#4d70ff]/90"
            >
              {saveMutation.isPending ? "Salvando..." : "Salvar Configuracao"}
            </Button>
            <Button
              variant="secondary"
              onClick={handleTest}
              disabled={testMutation.isPending || !chatId}
              className="flex-1"
            >
              {testMutation.isPending ? "Enviando..." : "Enviar Mensagem de Teste"}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
