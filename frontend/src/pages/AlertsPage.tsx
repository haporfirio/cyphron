import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { listAlerts, getAlertSummary } from "@/api/alerts";
import { listClients } from "@/api/clients";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ChevronDown, AlertTriangle, RefreshCw } from "lucide-react";
import { AlertSummaryBlock } from "@/components/features/alerts/AlertSummaryBlock";
import { AlertList } from "@/components/features/alerts/AlertList";
import { AlertTypeFilter, ALERT_TYPE_CATEGORY_MAP } from "@/components/features/alerts/AlertTypeFilter";

type ReadFilter = "all" | "unread";

const severityOptions = [
  { value: "", label: "Todas" },
  { value: "critical", label: "Critico" },
  { value: "high", label: "Alto" },
  { value: "info", label: "Info" },
] as const;

export function AlertsPage() {
  const [activeClientId, setActiveClientId] = useState<number | null>(null);
  const [severityFilter, setSeverityFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [readFilter, setReadFilter] = useState<ReadFilter>("all");

  // Fetch clients for tabs
  const { data: clients } = useQuery({
    queryKey: ["clients"],
    queryFn: listClients,
  });

  // Fetch alert summary
  const { data: summary } = useQuery({
    queryKey: ["alertSummary", activeClientId],
    queryFn: () =>
      getAlertSummary(activeClientId ?? undefined),
  });

  // Fetch alerts
  const { data: alertsResponse, isLoading: isLoadingAlerts, isError: isAlertsError, refetch: refetchAlerts } = useQuery({
    queryKey: ["alerts", activeClientId, severityFilter, readFilter],
    queryFn: () =>
      listAlerts({
        client_id: activeClientId ?? undefined,
        severity: severityFilter || undefined,
        status: readFilter === "unread" ? "unread" : undefined,
      }),
  });

  const allAlerts = alertsResponse?.alerts ?? [];
  const totalAlerts = alertsResponse?.total ?? 0;

  // Client-side type filtering (AND logic with severity filter)
  const alerts =
    typeFilter === "all"
      ? allAlerts
      : allAlerts.filter((a) => {
          const typesInCategory = ALERT_TYPE_CATEGORY_MAP[typeFilter];
          return typesInCategory?.includes(a.alert_type);
        });

  // Compute label for severity filter
  const selectedSeverityLabel =
    severityOptions.find((o) => o.value === severityFilter)?.label ?? "Todas";

  function handleTabChange(value: string) {
    if (value === "all") {
      setActiveClientId(null);
    } else {
      setActiveClientId(Number(value));
    }
  }

  return (
    <div>
      <h1 className="mb-8 text-xl font-semibold text-[#e2e8f0]">Alertas</h1>

      {/* Tabs */}
      <Tabs
        value={activeClientId === null ? "all" : String(activeClientId)}
        onValueChange={handleTabChange}
      >
        <TabsList variant="line" className="mb-6 w-full overflow-x-auto">
          <TabsTrigger value="all">
            Todos ({totalAlerts})
          </TabsTrigger>
          {clients?.map((client) => (
            <TabsTrigger key={client.id} value={String(client.id)}>
              {client.name}
            </TabsTrigger>
          ))}
        </TabsList>

        {/* Summary block */}
        {summary && (
          <div className="mb-6">
            <AlertSummaryBlock summary={summary} />
          </div>
        )}

        {/* Filters */}
        <div className="mb-6 flex items-center gap-3">
          {/* Severity dropdown */}
          <div className="flex items-center gap-2">
            <span className="text-xs uppercase tracking-[0.05em] text-[#94a3b8]">
              Severidade
            </span>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm" className="gap-1">
                  {selectedSeverityLabel}
                  <ChevronDown className="size-3.5" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                {severityOptions.map((opt) => (
                  <DropdownMenuItem
                    key={opt.value}
                    onClick={() => setSeverityFilter(opt.value)}
                  >
                    {opt.label}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>

          {/* Type filter */}
          <AlertTypeFilter value={typeFilter} onChange={setTypeFilter} />

          {/* Read filter */}
          <div className="flex items-center gap-1">
            <Button
              variant={readFilter === "all" ? "default" : "ghost"}
              size="sm"
              onClick={() => setReadFilter("all")}
            >
              Todos
            </Button>
            <Button
              variant={readFilter === "unread" ? "default" : "ghost"}
              size="sm"
              onClick={() => setReadFilter("unread")}
            >
              Nao lidos
            </Button>
          </div>
        </div>

        {/* Alert list -- TabsContent for each tab renders the same list */}
        <TabsContent value={activeClientId === null ? "all" : String(activeClientId)} forceMount>
          {isAlertsError ? (
            <div className="flex flex-col items-center justify-center py-24 text-center">
              <AlertTriangle className="mb-4 size-10 text-[#f59e0b]" />
              <h3 className="mb-2 text-xl font-semibold text-[#e2e8f0]">
                Erro ao carregar alertas
              </h3>
              <p className="mb-6 text-sm text-[#94a3b8]">
                Nao foi possivel carregar os alertas. Verifique sua conexao.
              </p>
              <Button variant="secondary" onClick={() => refetchAlerts()} className="gap-2">
                <RefreshCw className="size-4" />
                Tentar novamente
              </Button>
            </div>
          ) : (
            <AlertList alerts={alerts} isLoading={isLoadingAlerts} />
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
