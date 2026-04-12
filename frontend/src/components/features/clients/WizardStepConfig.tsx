import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { CheckCircle, XCircle, Loader2, Shield } from "lucide-react";

interface StepConfigData {
  cloudflareToken: string;
  emailAlertsEnabled: boolean;
  emailReportEnabled: boolean;
}

interface WizardStepConfigProps {
  data: StepConfigData;
  onChange: (data: StepConfigData) => void;
  errors: Record<string, string>;
  cfValidation: { valid: boolean; checked: boolean } | null;
  isValidatingCf: boolean;
}

export function WizardStepConfig({
  data,
  onChange,
  errors,
  cfValidation,
  isValidatingCf,
}: WizardStepConfigProps) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-medium text-white mb-1">Configuração</h2>
        <p className="text-sm text-[#6a8099] mb-5">Integrações opcionais e preferências de notificação.</p>
      </div>

      {/* Cloudflare token */}
      <div className="space-y-1.5">
        <Label htmlFor="wizard-cf-token" className="text-sm text-[#8fa3b8]">
          <Shield className="w-3.5 h-3.5 inline mr-1" />
          Token Cloudflare <span className="text-[#4a5e78]">(opcional)</span>
        </Label>
        <div className="flex items-center gap-2">
          <Input
            id="wizard-cf-token"
            value={data.cloudflareToken}
            onChange={(e) => onChange({ ...data, cloudflareToken: e.target.value })}
            placeholder="Token de API do Cloudflare"
            className="bg-[#0c1228] border-[#1c2a42] text-white placeholder:text-[#4a5e78]"
            type="password"
          />
          {isValidatingCf && <Loader2 className="w-5 h-5 text-[#6a8099] animate-spin shrink-0" />}
          {cfValidation?.checked && (
            cfValidation.valid ? (
              <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0" />
            ) : (
              <XCircle className="w-5 h-5 text-red-400 shrink-0" />
            )
          )}
        </div>
        {errors.cloudflareToken && <p className="text-xs text-red-400">{errors.cloudflareToken}</p>}
        <p className="text-xs text-[#4a5e78]">Habilita monitoramento de WAF, DDoS e tráfego via Cloudflare.</p>
      </div>

      {/* Email toggles */}
      <div className="space-y-4 pt-2">
        <div className="flex items-center justify-between">
          <div>
            <Label className="text-sm text-white">Alertas por email</Label>
            <p className="text-xs text-[#4a5e78]">Cliente recebe email quando alertas críticos são detectados.</p>
          </div>
          <Switch
            checked={data.emailAlertsEnabled}
            onCheckedChange={(checked) => onChange({ ...data, emailAlertsEnabled: checked })}
          />
        </div>
        <div className="flex items-center justify-between">
          <div>
            <Label className="text-sm text-white">Relatório mensal por email</Label>
            <p className="text-xs text-[#4a5e78]">Cliente recebe o relatório PDF mensal automaticamente.</p>
          </div>
          <Switch
            checked={data.emailReportEnabled}
            onCheckedChange={(checked) => onChange({ ...data, emailReportEnabled: checked })}
          />
        </div>
      </div>
    </div>
  );
}
