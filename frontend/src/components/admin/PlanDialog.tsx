import { useState, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { createPlan, updatePlan } from "@/api/admin";
import type { PlanData } from "@/types";

interface PlanDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  plan?: PlanData | null;
  onSuccess: () => void;
}

function slugify(text: string): string {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

const INTERVAL_OPTIONS = ["1", "3", "5", "10", "15"];

export function PlanDialog({
  open,
  onOpenChange,
  plan,
  onSuccess,
}: PlanDialogProps) {
  const isEdit = !!plan;

  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [monthlyPriceCents, setMonthlyPriceCents] = useState(0);
  const [setupFeeCents, setSetupFeeCents] = useState(0);
  const [stripePriceId, setStripePriceId] = useState("");
  const [stripeSetupPriceId, setStripeSetupPriceId] = useState("");
  const [maxDomains, setMaxDomains] = useState(1);
  const [maxEndpoints, setMaxEndpoints] = useState(1);
  const [monitorIntervalMinutes, setMonitorIntervalMinutes] = useState("5");
  const [isActive, setIsActive] = useState(true);

  useEffect(() => {
    if (open) {
      if (plan) {
        setName(plan.name);
        setSlug(plan.slug);
        setMonthlyPriceCents(plan.monthly_price_cents);
        setSetupFeeCents(plan.setup_fee_cents);
        setStripePriceId(plan.stripe_price_id ?? "");
        setStripeSetupPriceId(plan.stripe_setup_price_id ?? "");
        setMaxDomains(plan.max_domains);
        setMaxEndpoints(plan.max_endpoints);
        setMonitorIntervalMinutes(String(plan.monitor_interval_minutes));
        setIsActive(plan.is_active);
      } else {
        setName("");
        setSlug("");
        setMonthlyPriceCents(0);
        setSetupFeeCents(0);
        setStripePriceId("");
        setStripeSetupPriceId("");
        setMaxDomains(1);
        setMaxEndpoints(1);
        setMonitorIntervalMinutes("5");
        setIsActive(true);
      }
    }
  }, [open, plan]);

  const handleNameChange = (value: string) => {
    setName(value);
    if (!isEdit) {
      setSlug(slugify(value));
    }
  };

  const mutation = useMutation({
    mutationFn: () => {
      const data = {
        name,
        slug,
        monthly_price_cents: monthlyPriceCents,
        setup_fee_cents: setupFeeCents,
        stripe_price_id: stripePriceId.trim() || null,
        stripe_setup_price_id: stripeSetupPriceId.trim() || null,
        max_domains: maxDomains,
        max_endpoints: maxEndpoints,
        monitor_interval_minutes: Number(monitorIntervalMinutes),
        is_active: isActive,
      };
      if (isEdit && plan) {
        return updatePlan(plan.id, data);
      }
      return createPlan(data);
    },
    onSuccess: () => {
      toast.success(
        isEdit
          ? "Plano atualizado com sucesso."
          : "Plano criado com sucesso.",
      );
      onOpenChange(false);
      onSuccess();
    },
    onError: () => {
      toast.error(
        isEdit
          ? "Erro ao atualizar o plano. Tente novamente."
          : "Erro ao criar o plano. Tente novamente.",
      );
    },
  });

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle>
            {isEdit ? "Editar Plano" : "Criar Plano"}
          </DialogTitle>
        </DialogHeader>

        <div className="flex flex-col gap-4 py-2">
          {/* Nome do Plano */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-name">Nome do Plano</Label>
            <Input
              id="plan-name"
              value={name}
              onChange={(e) => handleNameChange(e.target.value)}
              placeholder="Ex: Completo"
            />
          </div>

          {/* Slug */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-slug">Slug (URL)</Label>
            <Input
              id="plan-slug"
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="Ex: completo"
            />
          </div>

          {/* Preco Mensal */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-monthly-price">Preco Mensal (centavos)</Label>
            <Input
              id="plan-monthly-price"
              type="number"
              value={monthlyPriceCents}
              onChange={(e) =>
                setMonthlyPriceCents(Number(e.target.value) || 0)
              }
              min={0}
            />
            <span className="text-xs text-[#94A3B8]">
              R${" "}
              {(monthlyPriceCents / 100).toLocaleString("pt-BR", {
                minimumFractionDigits: 2,
              })}
            </span>
          </div>

          {/* Taxa de Setup */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-setup-fee">Taxa de Setup (centavos)</Label>
            <Input
              id="plan-setup-fee"
              type="number"
              value={setupFeeCents}
              onChange={(e) =>
                setSetupFeeCents(Number(e.target.value) || 0)
              }
              min={0}
            />
            <span className="text-xs text-[#94A3B8]">
              R${" "}
              {(setupFeeCents / 100).toLocaleString("pt-BR", {
                minimumFractionDigits: 2,
              })}
            </span>
          </div>

          {/* Stripe Price ID (recurring) */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-stripe-price-id">
              Stripe Price ID — Mensal
            </Label>
            <Input
              id="plan-stripe-price-id"
              value={stripePriceId}
              onChange={(e) => setStripePriceId(e.target.value)}
              placeholder="price_..."
            />
            <span className="text-xs text-[#94A3B8]">
              Price ID recorrente do Stripe (produto mensal).
            </span>
          </div>

          {/* Stripe Setup Price ID (one-time) */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-stripe-setup-price-id">
              Stripe Price ID — Setup (one-time)
            </Label>
            <Input
              id="plan-stripe-setup-price-id"
              value={stripeSetupPriceId}
              onChange={(e) => setStripeSetupPriceId(e.target.value)}
              placeholder="price_..."
            />
            <span className="text-xs text-[#94A3B8]">
              Price ID one-time da taxa de setup. Quando preenchido, o
              checkout cobra o setup no dia 0 e inicia a recorrência com
              30 dias de trial.
            </span>
          </div>

          {/* Max Dominios */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-max-domains">Max Domínios</Label>
            <Input
              id="plan-max-domains"
              type="number"
              value={maxDomains}
              onChange={(e) =>
                setMaxDomains(Math.max(1, Number(e.target.value) || 1))
              }
              min={1}
            />
          </div>

          {/* Max Endpoints */}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="plan-max-endpoints">Max Endpoints</Label>
            <Input
              id="plan-max-endpoints"
              type="number"
              value={maxEndpoints}
              onChange={(e) =>
                setMaxEndpoints(Math.max(1, Number(e.target.value) || 1))
              }
              min={1}
            />
          </div>

          {/* Intervalo de Monitoramento */}
          <div className="flex flex-col gap-1.5">
            <Label>Intervalo de Monitoramento (min)</Label>
            <Select
              value={monitorIntervalMinutes}
              onValueChange={setMonitorIntervalMinutes}
            >
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Selecione" />
              </SelectTrigger>
              <SelectContent>
                {INTERVAL_OPTIONS.map((opt) => (
                  <SelectItem key={opt} value={opt}>
                    {opt} min
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Plano Ativo */}
          <div className="flex items-center justify-between">
            <Label htmlFor="plan-active">Plano Ativo</Label>
            <Switch
              id="plan-active"
              checked={isActive}
              onCheckedChange={setIsActive}
            />
          </div>
        </div>

        <DialogFooter className="gap-2 sm:gap-0">
          <Button
            variant="ghost"
            onClick={() => onOpenChange(false)}
            disabled={mutation.isPending}
          >
            Cancelar
          </Button>
          <Button
            onClick={() => mutation.mutate()}
            disabled={mutation.isPending || !name.trim()}
            className="bg-[#84FF00] hover:bg-[#84FF00]/90 text-white"
          >
            {mutation.isPending && (
              <Loader2 className="size-4 mr-2 animate-spin" />
            )}
            {isEdit ? "Salvar Alteracoes" : "Criar Plano"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
