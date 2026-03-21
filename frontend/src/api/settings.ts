import { apiClient } from "@/lib/api-client";
import type { OperatorSettings, OperatorSettingsUpdate } from "@/types";

export async function getOperatorSettings(): Promise<OperatorSettings> {
  return apiClient<OperatorSettings>("/api/settings/");
}

export async function updateOperatorSettings(
  data: OperatorSettingsUpdate,
): Promise<OperatorSettings> {
  return apiClient<OperatorSettings>("/api/settings/", {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function testTelegram(
  chatId: string,
): Promise<{ success: boolean; message: string }> {
  return apiClient<{ success: boolean; message: string }>(
    "/api/settings/telegram-test",
    {
      method: "POST",
      body: JSON.stringify({ chat_id: chatId }),
    },
  );
}
