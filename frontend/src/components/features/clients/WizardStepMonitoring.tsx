import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Plus, X, CheckCircle, XCircle, Loader2 } from "lucide-react";

interface StepMonitoringData {
  domains: string[];
  endpoints: string[];
}

interface EndpointStatus {
  reachable: boolean;
  error?: string | null;
}

interface WizardStepMonitoringProps {
  data: StepMonitoringData;
  onChange: (data: StepMonitoringData) => void;
  errors: Record<string, string>;
  endpointStatuses: Record<string, EndpointStatus>;
  isValidating: boolean;
}

export function WizardStepMonitoring({
  data,
  onChange,
  errors,
  endpointStatuses,
  isValidating,
}: WizardStepMonitoringProps) {
  function addDomain() {
    onChange({ ...data, domains: [...data.domains, ""] });
  }
  function removeDomain(index: number) {
    if (data.domains.length <= 1) return;
    onChange({ ...data, domains: data.domains.filter((_, i) => i !== index) });
  }
  function updateDomain(index: number, value: string) {
    const updated = [...data.domains];
    updated[index] = value;
    onChange({ ...data, domains: updated });
  }
  function addEndpoint() {
    onChange({ ...data, endpoints: [...data.endpoints, ""] });
  }
  function removeEndpoint(index: number) {
    if (data.endpoints.length <= 1) return;
    onChange({ ...data, endpoints: data.endpoints.filter((_, i) => i !== index) });
  }
  function updateEndpoint(index: number, value: string) {
    const updated = [...data.endpoints];
    updated[index] = value;
    onChange({ ...data, endpoints: updated });
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-medium text-white mb-1">Dominios e Endpoints</h2>
        <p className="text-sm text-[#6a8099] mb-5">
          Dominios para monitoramento de SSL e WHOIS. Endpoints para verificacao de disponibilidade.
        </p>
      </div>

      {/* Domains */}
      <div className="space-y-2">
        <Label className="text-sm text-[#8fa3b8]">Dominios</Label>
        {data.domains.map((domain, i) => (
          <div key={i} className="flex items-center gap-2">
            <Input
              value={domain}
              onChange={(e) => updateDomain(i, e.target.value)}
              placeholder="exemplo.com.br"
              className="bg-[#0c1228] border-[#1c2a42] text-white placeholder:text-[#4a5e78]"
            />
            {data.domains.length > 1 && (
              <Button variant="ghost" size="icon" onClick={() => removeDomain(i)} className="shrink-0 text-[#6a8099] hover:text-red-400">
                <X className="w-4 h-4" />
              </Button>
            )}
          </div>
        ))}
        {errors.domains && <p className="text-xs text-red-400">{errors.domains}</p>}
        <Button variant="ghost" size="sm" onClick={addDomain} className="text-[#0066FF] hover:text-[#0066FF]/80">
          <Plus className="w-3.5 h-3.5 mr-1" /> Adicionar dominio
        </Button>
      </div>

      {/* Endpoints */}
      <div className="space-y-2">
        <Label className="text-sm text-[#8fa3b8]">Endpoints (URLs)</Label>
        {data.endpoints.map((url, i) => (
          <div key={i} className="flex items-center gap-2">
            <Input
              value={url}
              onChange={(e) => updateEndpoint(i, e.target.value)}
              placeholder="https://exemplo.com.br/api/health"
              className="bg-[#0c1228] border-[#1c2a42] text-white placeholder:text-[#4a5e78] flex-1"
            />
            {/* Validation status icon */}
            {endpointStatuses[url] && (
              endpointStatuses[url].reachable ? (
                <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0" />
              ) : (
                <XCircle className="w-5 h-5 text-red-400 shrink-0" />
              )
            )}
            {data.endpoints.length > 1 && (
              <Button variant="ghost" size="icon" onClick={() => removeEndpoint(i)} className="shrink-0 text-[#6a8099] hover:text-red-400">
                <X className="w-4 h-4" />
              </Button>
            )}
          </div>
        ))}
        {errors.endpoints && <p className="text-xs text-red-400">{errors.endpoints}</p>}
        {isValidating && (
          <div className="flex items-center gap-2 text-xs text-[#6a8099]">
            <Loader2 className="w-3.5 h-3.5 animate-spin" /> Validando endpoints...
          </div>
        )}
        <Button variant="ghost" size="sm" onClick={addEndpoint} className="text-[#0066FF] hover:text-[#0066FF]/80">
          <Plus className="w-3.5 h-3.5 mr-1" /> Adicionar endpoint
        </Button>
      </div>
    </div>
  );
}
