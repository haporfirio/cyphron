import { TelegramSettings } from "@/components/features/settings/TelegramSettings";

export function SettingsPage() {
  return (
    <div className="mx-auto max-w-[600px]">
      <h1 className="mb-8 text-2xl font-semibold text-[#e2e8f0]">
        Configuracoes
      </h1>
      <TelegramSettings />
    </div>
  );
}
