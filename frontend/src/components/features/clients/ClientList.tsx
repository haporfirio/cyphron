import { Pencil, Trash2 } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";
import type { ClientListItem } from "@/types";

interface ClientListProps {
  clients: ClientListItem[];
  onEdit: (id: number) => void;
  onDelete: (client: ClientListItem) => void;
  isLoading?: boolean;
}

export function ClientList({
  clients,
  onEdit,
  onDelete,
  isLoading,
}: ClientListProps) {
  if (isLoading) {
    return (
      <div className="flex flex-col gap-[10px]">
        {[1, 2, 3].map((i) => (
          <Skeleton
            key={i}
            className="h-[82px] w-full bg-[#0D1630]"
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
        >
          {/* Left: avatar + info */}
          <div className="flex items-center gap-4">
            {/* Initials avatar */}
            <div
              className="flex items-center justify-center shrink-0"
              style={{
                width: '40px',
                height: '40px',
                backgroundColor: '#111E3A',
                border: '1px solid #1a2844',
                borderRadius: '50%',
                fontSize: '15px',
                fontWeight: 500,
                color: '#0066FF',
              }}
            >
              {client.name.charAt(0).toUpperCase()}
            </div>

            {/* Text info */}
            <div className="flex flex-col" style={{ gap: '4px' }}>
              <h3 style={{ fontSize: '16px', fontWeight: 500, color: '#FFFFFF' }}>
                {client.name}
              </h3>
              <p style={{ fontSize: '13px', color: '#4a5a6d' }}>
                {client.contact_email}
              </p>
              <p style={{ fontSize: '12px', color: '#4a5a6d' }}>
                {client.domain_count} dominios, {client.endpoint_count} endpoints
              </p>
            </div>
          </div>

          {/* Right: action icons */}
          <div className="flex items-center" style={{ gap: '8px' }}>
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
    </div>
  );
}
