import { Pencil, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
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
      <div className="flex flex-col gap-2">
        {[1, 2, 3].map((i) => (
          <Skeleton
            key={i}
            className="h-24 w-full rounded-lg bg-[#1e293b]"
          />
        ))}
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {clients.map((client) => (
        <div
          key={client.id}
          className="flex items-center justify-between rounded-lg border border-[#334155] bg-[#1e293b] p-4"
        >
          <div className="flex flex-col gap-1">
            <h3 className="text-xl font-semibold text-[#e2e8f0]">
              {client.name}
            </h3>
            <p className="text-sm text-[#94a3b8]">{client.contact_email}</p>
            <p className="text-xs text-[#94a3b8]">
              {client.domain_count} dominios, {client.endpoint_count} endpoints
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => onEdit(client.id)}
              aria-label={`Editar ${client.name}`}
            >
              <Pencil className="size-4" />
            </Button>
            <Button
              variant="destructive"
              size="icon"
              onClick={() => onDelete(client)}
              aria-label={`Remover ${client.name}`}
            >
              <Trash2 className="size-4" />
            </Button>
          </div>
        </div>
      ))}
    </div>
  );
}
