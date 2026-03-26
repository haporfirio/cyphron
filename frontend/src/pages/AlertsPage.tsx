import { useState, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listAlerts, getAlertSummary, bulkDeleteAlerts } from "@/api/alerts";
import { listClients } from "@/api/clients";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ChevronDown, AlertTriangle, RefreshCw, Trash2, CheckSquare, X } from "lucide-react";
import { toast } from "sonner";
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

  // Selection state
  const [selectionMode, setSelectionMode] = useState(false);
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());

  const queryClient = useQueryClient();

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

  // Bulk delete mutation
  const deleteMutation = useMutation({
    mutationFn: (ids: number[]) => bulkDeleteAlerts(ids),
    onSuccess: (data) => {
      toast.success(`${data.deleted} alerta(s) removido(s).`);
      setSelectedIds(new Set());
      setSelectionMode(false);
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alertSummary"] });
      queryClient.invalidateQueries({ queryKey: ["unreadCount"] });
    },
    onError: () => {
      toast.error("Erro ao deletar alertas.");
    },
  });

  const toggleSelect = useCallback((id: number) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }, []);

  const selectAll = useCallback(() => {
    setSelectedIds(new Set(alerts.map((a) => a.id)));
  }, [alerts]);

  const deselectAll = useCallback(() => {
    setSelectedIds(new Set());
  }, []);

  function exitSelectionMode() {
    setSelectionMode(false);
    setSelectedIds(new Set());
  }

  function handleDelete() {
    if (selectedIds.size === 0) return;
    deleteMutation.mutate([...selectedIds]);
  }

  // Compute label for severity filter
  const selectedSeverityLabel =
    severityOptions.find((o) => o.value === severityFilter)?.label ?? "Todas";

  function handleTabChange(value: string) {
    if (value === "all") {
      setActiveClientId(null);
    } else {
      setActiveClientId(Number(value));
    }
    exitSelectionMode();
  }

  const allVisibleSelected = alerts.length > 0 && alerts.every((a) => selectedIds.has(a.id));

  return (
    <div>
      <div className="mb-8 flex items-center justify-between">
        <h1 className="page-title">Alertas</h1>

        {/* Selection mode toggle */}
        {!selectionMode ? (
          <Button
            variant="outline"
            size="sm"
            onClick={() => setSelectionMode(true)}
            className="gap-1.5"
            disabled={alerts.length === 0}
          >
            <CheckSquare className="size-3.5" />
            Selecionar
          </Button>
        ) : (
          <Button
            variant="ghost"
            size="sm"
            onClick={exitSelectionMode}
            className="gap-1.5"
          >
            <X className="size-3.5" />
            Cancelar
          </Button>
        )}
      </div>

      {/* Selection toolbar */}
      {selectionMode && (
        <div className="mb-4 flex items-center gap-3 rounded-lg px-4 py-2.5" style={{ background: "#0c1228", border: "1px solid rgba(140,160,220,0.07)" }}>
          <div className="flex items-center gap-2">
            <Checkbox
              checked={allVisibleSelected}
              onCheckedChange={() => {
                if (allVisibleSelected) {
                  deselectAll();
                } else {
                  selectAll();
                }
              }}
            />
            <span className="text-sm text-[#8fa3b8]">
              {selectedIds.size === 0
                ? "Selecionar todos"
                : `${selectedIds.size} selecionado(s)`}
            </span>
          </div>

          <div className="ml-auto flex items-center gap-2">
            {selectedIds.size > 0 && (
              <Button
                variant="destructive"
                size="sm"
                onClick={handleDelete}
                disabled={deleteMutation.isPending}
                className="gap-1.5"
              >
                <Trash2 className="size-3.5" />
                {deleteMutation.isPending
                  ? "Removendo..."
                  : `Remover (${selectedIds.size})`}
              </Button>
            )}
          </div>
        </div>
      )}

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
            <span className="text-xs uppercase tracking-[0.05em] text-[#8fa3b8]">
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
              <AlertTriangle className="mb-4 size-10 text-[#f5a31a]" />
              <h3 className="mb-2 text-xl font-semibold text-white">
                Erro ao carregar alertas
              </h3>
              <p className="mb-6 text-sm text-[#8fa3b8]">
                Nao foi possivel carregar os alertas. Verifique sua conexao.
              </p>
              <Button variant="secondary" onClick={() => refetchAlerts()} className="gap-2">
                <RefreshCw className="size-4" />
                Tentar novamente
              </Button>
            </div>
          ) : (
            <AlertList
              alerts={alerts}
              isLoading={isLoadingAlerts}
              selectionMode={selectionMode}
              selectedIds={selectedIds}
              onToggleSelect={toggleSelect}
            />
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
