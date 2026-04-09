import { Badge } from "@/components/ui/badge";

interface SubscriptionBadgeProps {
  status: string | null;
}

const statusMap: Record<
  string,
  { label: string; color: string; bg: string }
> = {
  active: {
    label: "Ativo",
    color: "#10B981",
    bg: "rgba(16,185,129,0.1)",
  },
  trialing: {
    label: "Trial",
    color: "#3B82F6",
    bg: "rgba(59,130,246,0.1)",
  },
  past_due: {
    label: "Inadimplente",
    color: "#F59E0B",
    bg: "rgba(245,158,11,0.1)",
  },
  canceled: {
    label: "Cancelado",
    color: "#EF4444",
    bg: "rgba(239,68,68,0.1)",
  },
  pending: {
    label: "Pendente",
    color: "#475569",
    bg: "rgba(71,85,105,0.28)",
  },
};

const defaultStatus = {
  label: "Sem plano",
  color: "#475569",
  bg: "rgba(71,85,105,0.28)",
};

export function SubscriptionBadge({ status }: SubscriptionBadgeProps) {
  const config = status ? statusMap[status] ?? defaultStatus : defaultStatus;

  return (
    <Badge
      variant="outline"
      className="border-transparent"
      style={{
        color: config.color,
        backgroundColor: config.bg,
      }}
    >
      {config.label}
    </Badge>
  );
}
