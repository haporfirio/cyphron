import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import type { Alert } from "@/types";

interface AlertTimelineProps {
  alert: Alert;
}

interface TimelineEvent {
  label: string;
  timestamp: string | null;
}

export function AlertTimeline({ alert }: AlertTimelineProps) {
  const events: TimelineEvent[] = [
    { label: "Alerta criado", timestamp: alert.created_at },
    { label: "Marcado como lido", timestamp: alert.read_at },
    { label: "Marcado como resolvido", timestamp: alert.resolved_at },
  ];

  const visibleEvents = events.filter((e) => e.timestamp !== null);

  return (
    <div className="flex flex-col">
      {visibleEvents.map((event, index) => (
        <div key={event.label} className="flex gap-3">
          {/* Timeline visual */}
          <div className="flex flex-col items-center">
            <div className="mt-1.5 size-2.5 shrink-0 rounded-full bg-[#00C853]" />
            {index < visibleEvents.length - 1 && (
              <div className="w-px flex-1 bg-[rgba(140,160,220,0.07)]" />
            )}
          </div>

          {/* Event content */}
          <div className="pb-4">
            <p className="text-sm text-white">{event.label}</p>
            <p className="text-xs text-[#8fa3b8]">
              {event.timestamp
                ? format(new Date(event.timestamp), "dd/MM/yyyy 'as' HH:mm", {
                    locale: ptBR,
                  })
                : ""}
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}
