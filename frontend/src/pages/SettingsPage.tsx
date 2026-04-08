import { TelegramSettings } from "@/components/features/settings/TelegramSettings";
import { ChangePasswordForm } from "@/components/features/settings/ChangePasswordForm";

export function SettingsPage() {
  return (
    <div className="mx-auto max-w-[600px]">
      <h1 className="mb-8 text-2xl font-semibold text-white">
        Configurações
      </h1>
      <div className="flex flex-col gap-6">
        <ChangePasswordForm />
        <TelegramSettings />
      </div>
    </div>
  );
}
