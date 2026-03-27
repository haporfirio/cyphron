import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface StepInfoData {
  name: string;
  email: string;
}

interface WizardStepInfoProps {
  data: StepInfoData;
  onChange: (data: StepInfoData) => void;
  errors: Record<string, string>;
}

export function WizardStepInfo({ data, onChange, errors }: WizardStepInfoProps) {
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-medium text-white mb-1">Informacoes do Cliente</h2>
        <p className="text-sm text-[#6a8099] mb-5">Dados basicos para identificacao e contato.</p>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="wizard-name" className="text-sm text-[#8fa3b8]">Nome do cliente</Label>
        <Input
          id="wizard-name"
          value={data.name}
          onChange={(e) => onChange({ ...data, name: e.target.value })}
          placeholder="Ex: Empresa Exemplo Ltda"
          className="bg-[#0c1228] border-[#1c2a42] text-white placeholder:text-[#4a5e78]"
        />
        {errors.name && <p className="text-xs text-red-400 mt-1">{errors.name}</p>}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="wizard-email" className="text-sm text-[#8fa3b8]">Email de contato</Label>
        <Input
          id="wizard-email"
          type="email"
          value={data.email}
          onChange={(e) => onChange({ ...data, email: e.target.value })}
          placeholder="contato@empresa.com.br"
          className="bg-[#0c1228] border-[#1c2a42] text-white placeholder:text-[#4a5e78]"
        />
        {errors.email && <p className="text-xs text-red-400 mt-1">{errors.email}</p>}
        <p className="text-xs text-[#4a5e78]">Usado para envio de alertas e relatorios mensais.</p>
      </div>
    </div>
  );
}
