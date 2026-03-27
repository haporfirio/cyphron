import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ChevronLeft, ChevronRight, Loader2 } from "lucide-react";
import { WizardProgress } from "./WizardProgress";
import { WizardStepInfo } from "./WizardStepInfo";
import { WizardStepMonitoring } from "./WizardStepMonitoring";
import { WizardStepConfig } from "./WizardStepConfig";
import {
  createClient,
  validateEndpoint,
  activateClient,
  validateCfToken,
} from "@/api/clients";
import type { EndpointValidation } from "@/api/clients";
import { ApiError } from "@/lib/api-client";

type WizardStep = 1 | 2 | 3;

interface WizardData {
  name: string;
  email: string;
  domains: string[];
  endpoints: string[];
  cloudflareToken: string;
  emailAlertsEnabled: boolean;
  emailReportEnabled: boolean;
}

const INITIAL_DATA: WizardData = {
  name: "",
  email: "",
  domains: [""],
  endpoints: [""],
  cloudflareToken: "",
  emailAlertsEnabled: false,
  emailReportEnabled: false,
};

interface OnboardingWizardProps {
  onComplete: () => void;
  onCancel: () => void;
}

export function OnboardingWizard({ onComplete, onCancel }: OnboardingWizardProps) {
  const [step, setStep] = useState<WizardStep>(1);
  const [data, setData] = useState<WizardData>(INITIAL_DATA);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isValidating, setIsValidating] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [endpointStatuses, setEndpointStatuses] = useState<Record<string, { reachable: boolean; error?: string | null }>>({});
  const [cfValidation, setCfValidation] = useState<{ valid: boolean; checked: boolean } | null>(null);

  // EMAIL_REGEX for basic client-side validation
  const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const DOMAIN_REGEX = /^[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]*[a-zA-Z0-9])?)*\.[a-zA-Z]{2,}$/;

  function validateStep1(): boolean {
    const errs: Record<string, string> = {};
    if (!data.name.trim()) errs.name = "Nome e obrigatorio.";
    else if (data.name.trim().length > 255) errs.name = "Nome muito longo (max 255 caracteres).";
    if (!data.email.trim()) errs.email = "Email e obrigatorio.";
    else if (!EMAIL_REGEX.test(data.email.trim())) errs.email = "Email invalido.";
    setErrors(errs);
    return Object.keys(errs).length === 0;
  }

  async function validateStep2(): Promise<boolean> {
    const errs: Record<string, string> = {};
    const filledDomains = data.domains.filter((d) => d.trim());
    const filledEndpoints = data.endpoints.filter((e) => e.trim());

    if (filledDomains.length === 0) errs.domains = "Pelo menos um dominio e obrigatorio.";
    else {
      for (const d of filledDomains) {
        if (!DOMAIN_REGEX.test(d.trim())) {
          errs.domains = `Dominio invalido: ${d}`;
          break;
        }
      }
    }
    if (filledEndpoints.length === 0) errs.endpoints = "Pelo menos um endpoint e obrigatorio.";
    else {
      for (const e of filledEndpoints) {
        if (!e.trim().startsWith("http://") && !e.trim().startsWith("https://")) {
          errs.endpoints = `Endpoint deve comecar com http:// ou https://: ${e}`;
          break;
        }
      }
    }

    if (Object.keys(errs).length > 0) {
      setErrors(errs);
      return false;
    }

    // Validate endpoint accessibility per D-03 / OPS-02
    setIsValidating(true);
    const statuses: Record<string, { reachable: boolean; error?: string | null }> = {};
    let allReachable = true;

    try {
      const results = await Promise.all(
        filledEndpoints.map(async (url) => {
          const result = await validateEndpoint(url.trim());
          return { url: url.trim(), result };
        })
      );

      for (const { url, result } of results) {
        statuses[url] = { reachable: result.reachable, error: result.error };
        if (!result.reachable) allReachable = false;
      }
      setEndpointStatuses(statuses);

      if (!allReachable) {
        const unreachable = results.filter((r) => !r.result.reachable);
        errs.endpoints = `${unreachable.length} endpoint(s) inacessivel(is). Verifique os URLs marcados em vermelho.`;
      }
    } catch {
      errs.endpoints = "Erro ao validar endpoints. Tente novamente.";
    } finally {
      setIsValidating(false);
    }

    setErrors(errs);
    return Object.keys(errs).length === 0;
  }

  async function validateStep3(): Promise<boolean> {
    const errs: Record<string, string> = {};

    // Cloudflare token validation (only if provided) per D-03 / OPS-02
    if (data.cloudflareToken.trim()) {
      setIsValidating(true);
      try {
        // Need a temporary client ID for validation -- create client first in pending state
        // For now, validate token format only; full validation happens after creation
        // We'll validate after client creation in handleSubmit
        setCfValidation(null);
      } finally {
        setIsValidating(false);
      }
    }

    setErrors(errs);
    return Object.keys(errs).length === 0;
  }

  async function handleAdvance() {
    if (step === 1) {
      if (validateStep1()) setStep(2);
    } else if (step === 2) {
      const valid = await validateStep2();
      if (valid) setStep(3);
    } else if (step === 3) {
      const valid = await validateStep3();
      if (valid) await handleSubmit();
    }
  }

  function handleBack() {
    if (step > 1) setStep((s) => (s - 1) as WizardStep);
  }

  async function handleSubmit() {
    setIsSubmitting(true);
    try {
      const filledDomains = data.domains.filter((d) => d.trim());
      const filledEndpoints = data.endpoints.filter((e) => e.trim());

      // 1. Create client (starts as "pending" per backend default)
      const createPayload: any = {
        name: data.name.trim(),
        email: data.email.trim(),
        domains: filledDomains.map((d) => ({ domain: d.trim() })),
        endpoints: filledEndpoints.map((e) => ({ url: e.trim() })),
        email_alerts_enabled: data.emailAlertsEnabled,
        email_report_enabled: data.emailReportEnabled,
      };
      if (data.cloudflareToken.trim()) {
        createPayload.cloudflare_token = data.cloudflareToken.trim();
      }

      const client = await createClient(createPayload);

      // 2. If CF token provided, validate it (now that we have client ID)
      if (data.cloudflareToken.trim()) {
        try {
          const cfResult = await validateCfToken(client.id, data.cloudflareToken.trim());
          setCfValidation({ valid: cfResult.valid, checked: true });
          if (!cfResult.valid) {
            toast.warning("Token Cloudflare invalido. Cliente criado sem integracao Cloudflare.");
          }
        } catch {
          toast.warning("Nao foi possivel validar o token Cloudflare.");
        }
      }

      // 3. Activate client per D-04
      await activateClient(client.id);

      toast.success(`Cliente "${data.name}" cadastrado e ativado com sucesso!`);
      onComplete();
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        toast.error("Ja existe um cliente com este nome.");
        setStep(1);
        setErrors({ name: "Ja existe um cliente com este nome." });
      } else {
        toast.error("Erro ao criar cliente. Tente novamente.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-lg">
      <WizardProgress currentStep={step} />

      <div className="rounded-lg border border-[#1c2a42] bg-[#0f1729] p-6">
        {step === 1 && (
          <WizardStepInfo
            data={{ name: data.name, email: data.email }}
            onChange={(d) => setData({ ...data, ...d })}
            errors={errors}
          />
        )}
        {step === 2 && (
          <WizardStepMonitoring
            data={{ domains: data.domains, endpoints: data.endpoints }}
            onChange={(d) => setData({ ...data, ...d })}
            errors={errors}
            endpointStatuses={endpointStatuses}
            isValidating={isValidating}
          />
        )}
        {step === 3 && (
          <WizardStepConfig
            data={{
              cloudflareToken: data.cloudflareToken,
              emailAlertsEnabled: data.emailAlertsEnabled,
              emailReportEnabled: data.emailReportEnabled,
            }}
            onChange={(d) => setData({ ...data, ...d })}
            errors={errors}
            cfValidation={cfValidation}
            isValidatingCf={isValidating}
          />
        )}

        {/* Navigation buttons */}
        <div className="flex items-center justify-between mt-8 pt-5 border-t border-[#1c2a42]">
          <div>
            {step > 1 ? (
              <Button variant="ghost" onClick={handleBack} disabled={isSubmitting} className="text-[#6a8099] hover:text-white">
                <ChevronLeft className="w-4 h-4 mr-1" /> Voltar
              </Button>
            ) : (
              <Button variant="ghost" onClick={onCancel} className="text-[#6a8099] hover:text-white">
                Cancelar
              </Button>
            )}
          </div>
          <Button
            onClick={handleAdvance}
            disabled={isValidating || isSubmitting}
            className="bg-[#0066FF] text-white hover:bg-[#0066FF]/90 px-6"
          >
            {isValidating || isSubmitting ? (
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
            ) : null}
            {step === 3 ? "Finalizar" : "Avancar"}
            {step < 3 && <ChevronRight className="w-4 h-4 ml-1" />}
          </Button>
        </div>
      </div>
    </div>
  );
}
