import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { Client } from "@/types";
import { MonitorConfigSection } from "./MonitorConfigSection";
import { ApiKeySection } from "./ApiKeySection";
import { CountrySelect } from "./CountrySelect";
import { CloudflareTokenSection } from "./CloudflareTokenSection";
import { CveScanConfigSection } from "./CveScanConfigSection";

interface ClientFormProps {
  client: Client | null;
  onSubmit: (data: {
    name: string;
    contact_email: string;
    domains: { domain: string }[];
    endpoints: { url: string }[];
  }) => void;
  onCancel: () => void;
  isSubmitting: boolean;
}

interface FormErrors {
  name?: string;
  contact_email?: string;
  domains?: string;
  endpoints?: string;
}

export function ClientForm({
  client,
  onSubmit,
  onCancel,
  isSubmitting,
}: ClientFormProps) {
  const isEdit = client !== null;

  const [name, setName] = useState(client?.name ?? "");
  const [contactEmail, setContactEmail] = useState(
    client?.contact_email ?? "",
  );
  const [domains, setDomains] = useState<string[]>(
    client?.domains.map((d) => d.domain) ?? [""],
  );
  const [endpoints, setEndpoints] = useState<string[]>(
    client?.endpoints.map((e) => e.url) ?? [""],
  );
  const [errors, setErrors] = useState<FormErrors>({});

  // Phase 3 config state (edit mode only)
  const [apiKey, setApiKey] = useState<string | null>(
    (client as Record<string, unknown>)?.api_key as string | null ?? null,
  );
  const [expectedCountries, setExpectedCountries] = useState<string[]>(
    ((client as Record<string, unknown>)?.expected_countries as string[]) ?? [],
  );
  const [hasCfToken, setHasCfToken] = useState(
    !!(client as Record<string, unknown>)?.cloudflare_token,
  );

  function validate(): boolean {
    const newErrors: FormErrors = {};

    if (!name.trim()) {
      newErrors.name = "Nome da empresa e obrigatorio.";
    }

    if (!contactEmail.trim()) {
      newErrors.contact_email = "Email de contato e obrigatorio.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contactEmail)) {
      newErrors.contact_email = "Email invalido.";
    }

    const validDomains = domains.filter((d) => d.trim());
    if (validDomains.length === 0) {
      newErrors.domains = "Adicione pelo menos um dominio.";
    }

    const validEndpoints = endpoints.filter((e) => e.trim());
    if (validEndpoints.length === 0) {
      newErrors.endpoints = "Adicione pelo menos um endpoint.";
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!validate()) return;

    onSubmit({
      name: name.trim(),
      contact_email: contactEmail.trim(),
      domains: domains
        .filter((d) => d.trim())
        .map((d) => ({ domain: d.trim() })),
      endpoints: endpoints
        .filter((e) => e.trim())
        .map((e) => ({ url: e.trim() })),
    });
  }

  function addDomain() {
    setDomains([...domains, ""]);
  }

  function removeDomain(index: number) {
    if (domains.length <= 1) return;
    setDomains(domains.filter((_, i) => i !== index));
  }

  function updateDomain(index: number, value: string) {
    const updated = [...domains];
    updated[index] = value;
    setDomains(updated);
  }

  function addEndpoint() {
    setEndpoints([...endpoints, ""]);
  }

  function removeEndpoint(index: number) {
    if (endpoints.length <= 1) return;
    setEndpoints(endpoints.filter((_, i) => i !== index));
  }

  function updateEndpoint(index: number, value: string) {
    const updated = [...endpoints];
    updated[index] = value;
    setEndpoints(updated);
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      {/* Nome da Empresa */}
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="client-name">Nome da Empresa</Label>
        <Input
          id="client-name"
          placeholder="Ex: Empresa ABC"
          value={name}
          onChange={(e) => setName(e.target.value)}
          aria-invalid={!!errors.name}
          className={errors.name ? "border-[#ef4444]" : ""}
        />
        {errors.name && (
          <p className="text-xs text-[#ef4444]">{errors.name}</p>
        )}
      </div>

      {/* Email de Contato */}
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="client-email">Email de Contato</Label>
        <Input
          id="client-email"
          type="email"
          placeholder="contato@empresa.com"
          value={contactEmail}
          onChange={(e) => setContactEmail(e.target.value)}
          aria-invalid={!!errors.contact_email}
          className={errors.contact_email ? "border-[#ef4444]" : ""}
        />
        {errors.contact_email && (
          <p className="text-xs text-[#ef4444]">{errors.contact_email}</p>
        )}
      </div>

      {/* Dominios */}
      <div className="flex flex-col gap-2">
        <Label>Dominios</Label>
        {domains.map((domain, index) => (
          <div key={index} className="flex items-center gap-2">
            <Input
              placeholder="exemplo.com.br"
              value={domain}
              onChange={(e) => updateDomain(index, e.target.value)}
              className={errors.domains ? "border-[#ef4444]" : ""}
            />
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="shrink-0"
              onClick={() => removeDomain(index)}
              disabled={domains.length <= 1}
              aria-label="Remover dominio"
            >
              <Trash2 className="size-4" />
            </Button>
          </div>
        ))}
        {errors.domains && (
          <p className="text-xs text-[#ef4444]">{errors.domains}</p>
        )}
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="w-fit"
          onClick={addDomain}
        >
          <Plus className="size-4" />
          Adicionar Dominio
        </Button>
      </div>

      {/* Endpoints */}
      <div className="flex flex-col gap-2">
        <Label>Endpoints</Label>
        {endpoints.map((endpoint, index) => (
          <div key={index} className="flex items-center gap-2">
            <Input
              placeholder="https://exemplo.com.br/api/health"
              value={endpoint}
              onChange={(e) => updateEndpoint(index, e.target.value)}
              className={errors.endpoints ? "border-[#ef4444]" : ""}
            />
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="shrink-0"
              onClick={() => removeEndpoint(index)}
              disabled={endpoints.length <= 1}
              aria-label="Remover endpoint"
            >
              <Trash2 className="size-4" />
            </Button>
          </div>
        ))}
        {errors.endpoints && (
          <p className="text-xs text-[#ef4444]">{errors.endpoints}</p>
        )}
        <Button
          type="button"
          variant="ghost"
          size="sm"
          className="w-fit"
          onClick={addEndpoint}
        >
          <Plus className="size-4" />
          Adicionar Endpoint
        </Button>
      </div>

      {/* Actions */}
      <div className="mt-4 flex flex-col gap-2">
        <Button
          type="submit"
          disabled={isSubmitting}
          className="w-full bg-[#0066FF] text-white hover:bg-[#0066FF]/90"
        >
          {isSubmitting
            ? "Salvando..."
            : isEdit
              ? "Salvar Alteracoes"
              : "Salvar Cliente"}
        </Button>
        <Button
          type="button"
          variant="secondary"
          className="w-full"
          onClick={onCancel}
        >
          {isEdit ? "Cancelar Edicao" : "Cancelar Cadastro"}
        </Button>
      </div>

      {/* Monitoring config -- only in edit mode */}
      {isEdit && client && (
        <MonitorConfigSection clientId={client.id} />
      )}

      {/* Phase 3 config sections -- only in edit mode */}
      {isEdit && client && (
        <>
          <ApiKeySection
            clientId={client.id}
            apiKey={apiKey}
            onApiKeyChange={setApiKey}
          />
          <CountrySelect
            clientId={client.id}
            selectedCountries={expectedCountries}
            onCountriesChange={setExpectedCountries}
          />
          <CloudflareTokenSection
            clientId={client.id}
            hasToken={hasCfToken}
            onTokenChange={setHasCfToken}
          />
          <CveScanConfigSection
            clientId={client.id}
            lastScan={
              ((client as Record<string, unknown>)?.cve_data as Record<string, unknown>)
                ?.last_scan as string | null ?? null
            }
            cveEnabled={true}
          />
        </>
      )}
    </form>
  );
}
