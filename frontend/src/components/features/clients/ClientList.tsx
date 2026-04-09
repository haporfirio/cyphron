import { Pencil, Trash2, Mail } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { ClientListItem } from "@/types";

const AVATAR_GRADIENTS: Record<string, string> = {
  I: "linear-gradient(135deg, #00C853, #008F3A)",
  L: "linear-gradient(135deg, #8b5cf6, #6d28d9)",
  Z: "linear-gradient(135deg, #1dc87a, #0d9856)",
  A: "linear-gradient(135deg, #f5a31a, #c47d0a)",
  B: "linear-gradient(135deg, #f03c3c, #b91c1c)",
  C: "linear-gradient(135deg, #06b6d4, #0e7490)",
  D: "linear-gradient(135deg, #8b5cf6, #00C853)",
  E: "linear-gradient(135deg, #1dc87a, #00C853)",
  F: "linear-gradient(135deg, #f5a31a, #f03c3c)",
};

function getAvatarGradient(name: string): string {
  const initial = name.charAt(0).toUpperCase();
  return AVATAR_GRADIENTS[initial] ?? "linear-gradient(135deg, #00C853, #008F3A)";
}

const STATUS_STYLES: Record<string, { label: string; className: string }> = {
  active: { label: "Ativo", className: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30" },
  pending: { label: "Pendente", className: "bg-amber-500/15 text-amber-400 border-amber-500/30" },
  suspended: { label: "Suspenso", className: "bg-red-500/15 text-red-400 border-red-500/30" },
};

interface ClientListProps {
  clients: ClientListItem[];
  onEdit: (id: number) => void;
  onDelete: (client: ClientListItem) => void;
  onInvite?: (client: ClientListItem) => void;
  isLoading?: boolean;
}

export function ClientList({
  clients,
  onEdit,
  onDelete,
  onInvite,
  isLoading,
}: ClientListProps) {
  if (isLoading) {
    return (
      <div className="flex flex-col gap-[10px]">
        {[1, 2, 3].map((i) => (
          <Skeleton
            key={i}
            className="h-[82px] w-full bg-[#141f35]"
            style={{ borderRadius: '10px' }}
          />
        ))}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-[10px]">
      {clients.map((client) => (
        <div
          key={client.id}
          className="client-card flex items-center justify-between"
          style={{ opacity: 1 }}
        >
          {/* Left: avatar + info */}
          <div className="flex items-center gap-4">
            {/* Initials avatar */}
            <div
              className="flex items-center justify-center shrink-0"
              style={{
                width: '40px',
                height: '40px',
                background: getAvatarGradient(client.name),
                borderRadius: '50%',
                fontSize: '15px',
                fontWeight: 600,
                color: '#ffffff',
                fontFamily: "var(--font-heading)",
              }}
            >
              {client.name.charAt(0).toUpperCase()}
            </div>

            {/* Text info */}
            <div className="flex flex-col" style={{ gap: '4px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 500, color: '#FFFFFF' }}>
                {client.name}
              </h3>
              <div className="flex items-center gap-2">
                <p style={{ fontSize: '13px', color: '#6a8099' }}>
                  {client.email}
                </p>
                <Badge variant="outline" className={`text-[11px] px-1.5 py-0 ${STATUS_STYLES[client.setup_status]?.className ?? STATUS_STYLES.pending.className}`}>
                  {STATUS_STYLES[client.setup_status]?.label ?? "Pendente"}
                </Badge>
              </div>
              <p style={{ fontSize: '12px', color: '#6a8099' }}>
                {client.domain_count} dominios, {client.endpoint_count} endpoints
              </p>
            </div>
          </div>

          {/* Right: action icons */}
          <div className="client-actions flex items-center" style={{ gap: '8px' }}>
            {onInvite && (
              <button
                className="action-icon edit-icon"
                onClick={() => onInvite(client)}
                aria-label={`Convidar ${client.name}`}
                title="Convidar"
              >
                <Mail style={{ width: '18px', height: '18px' }} />
              </button>
            )}
            <button
              className="action-icon edit-icon"
              onClick={() => onEdit(client.id)}
              aria-label={`Editar ${client.name}`}
            >
              <Pencil style={{ width: '18px', height: '18px' }} />
            </button>
            <button
              className="action-icon delete-icon"
              onClick={() => onDelete(client)}
              aria-label={`Remover ${client.name}`}
            >
              <Trash2 style={{ width: '18px', height: '18px' }} />
            </button>
          </div>
        </div>
      ))}
      {clients.length > 0 && (
        <div className="list-end-indicator">
          {clients.length} {clients.length === 1 ? "cliente" : "clientes"} · todos exibidos
        </div>
      )}
    </div>
  );
}
