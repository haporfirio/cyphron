import { useState, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listAlerts, getAlertSummary, bulkDeleteAlerts } from "@/api/alerts";
import { listClients } from "@/api/clients";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { ChevronDown, AlertTriangle, RefreshCw, Trash2, CheckSquare, X, Filter } from "lucide-react";
import { toast } from "sonner";
import { AlertSummaryBlock } from "@/components/features/alerts/AlertSummaryBlock";
import { AlertList } from "@/components/features/alerts/AlertList";
import { AlertTypeFilter, ALERT_TYPE_CATEGORY_MAP } from "@/components/features/alerts/AlertTypeFilter";

type ReadFilter = "all" | "unread";

const severityOptions = [
  { value: "", label: "Todas" },
  { value: "critical", label: "Crítico" },
  { value: "high", label: "Alto" },
  { value: "info", label: "Info" },
] as const;

export function AlertsPage() {
  const [activeClientId, setActiveClientId] = useState<number | null>(null);
  const [severityFilter, setSeverityFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [readFilter, setReadFilter] = useState<ReadFilter>("all");

  const [selectionMode, setSelectionMode] = useState(false);
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());

  const queryClient = useQueryClient();

  const { data: clients } = useQuery({ queryKey: ["clients"], queryFn: listClients });
  const { data: summary } = useQuery({ queryKey: ["alertSummary", activeClientId], queryFn: () => getAlertSummary(activeClientId ?? undefined) });

  const { data: alertsResponse, isLoading: isLoadingAlerts, isError: isAlertsError, refetch: refetchAlerts } = useQuery({
    queryKey: ["alerts", activeClientId, severityFilter, readFilter],
    queryFn: () => listAlerts({ client_id: activeClientId ?? undefined, severity: severityFilter || undefined, status: readFilter === "unread" ? "unread" : undefined }),
  });

  const allAlerts = alertsResponse?.alerts ?? [];

  const alerts = typeFilter === "all" ? allAlerts : allAlerts.filter((a) => {
    const typesInCategory = ALERT_TYPE_CATEGORY_MAP[typeFilter];
    return typesInCategory?.includes(a.alert_type);
  });

  const deleteMutation = useMutation({
    mutationFn: (ids: number[]) => bulkDeleteAlerts(ids),
    onSuccess: (data) => {
      toast.success(`${data.deleted} alerta(s) resolvido(s).`);
      setSelectedIds(new Set());
      setSelectionMode(false);
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alertSummary"] });
    },
  });

  const toggleSelect = useCallback((id: number) => {
    setSelectedIds((prev) => { const next = new Set(prev); if (next.has(id)) next.delete(id); else next.add(id); return next; });
  }, []);

  const selectAll = useCallback(() => setSelectedIds(new Set(alerts.map((a) => a.id))), [alerts]);
  const deselectAll = useCallback(() => setSelectedIds(new Set()), []);

  function exitSelectionMode() { setSelectionMode(false); setSelectedIds(new Set()); }
  function handleDelete() { if (selectedIds.size > 0) deleteMutation.mutate([...selectedIds]); }

  const selectedSeverityLabel = severityOptions.find((o) => o.value === severityFilter)?.label ?? "Todas";
  function handleTabChange(value: string) { setActiveClientId(value === "all" ? null : Number(value)); exitSelectionMode(); }

  const allVisibleSelected = alerts.length > 0 && alerts.every((a) => selectedIds.has(a.id));

  return (
    <div className="pb-12">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="font-heading text-2xl font-semibold text-text-primary tracking-tight">Painel de Alertas</h1>
        {!selectionMode ? (
          <Button variant="outline" size="sm" onClick={() => setSelectionMode(true)} disabled={alerts.length === 0} className="border-border hover:bg-bg-hover">
            <CheckSquare className="size-4 mr-2" /> Seleção Múltipla
          </Button>
        ) : (
          <Button variant="ghost" size="sm" onClick={exitSelectionMode} className="text-text-secondary hover:text-white">
            <X className="size-4 mr-2" /> Cancelar
          </Button>
        )}
      </div>

      {selectionMode && (
        <div className="mb-6 flex items-center gap-3 rounded-xl px-5 py-3 bg-bg-surface border border-border shadow-sm">
          <div className="flex items-center gap-3">
            <Checkbox checked={allVisibleSelected} onCheckedChange={() => allVisibleSelected ? deselectAll() : selectAll()} />
            <span className="text-sm font-medium text-text-secondary">
              {selectedIds.size === 0 ? "Selecionar tudo na página" : `${selectedIds.size} selecionado(s)`}
            </span>
          </div>
          <div className="ml-auto flex items-center gap-2">
            {selectedIds.size > 0 && (
              <Button variant="destructive" size="sm" onClick={handleDelete} disabled={deleteMutation.isPending}>
                <Trash2 className="size-4 mr-2" />
                {deleteMutation.isPending ? "Processando..." : `Resolver (${selectedIds.size})`}
              </Button>
            )}
          </div>
        </div>
      )}

      <Tabs value={activeClientId === null ? "all" : String(activeClientId)} onValueChange={handleTabChange}>
        <TabsList className="mb-6 bg-bg-surface border border-border p-1">
          <TabsTrigger value="all" className="rounded-md">Visão Geral</TabsTrigger>
          {clients?.map((client) => (
            <TabsTrigger key={client.id} value={String(client.id)} className="rounded-md">{client.name}</TabsTrigger>
          ))}
        </TabsList>

        {summary && (
          <div className="mb-8">
            <AlertSummaryBlock summary={summary} />
          </div>
        )}

        {/* Barra de Filtros Estilo Terminal */}
        <div className="mb-4 flex flex-wrap items-center gap-4 bg-bg-card border border-border rounded-xl p-3">
          <div className="flex items-center gap-2 text-text-muted px-2">
            <Filter className="size-4" />
            <span className="text-xs uppercase font-bold tracking-widest">Filtros</span>
          </div>

          <div className="h-6 w-px bg-border hidden sm:block"></div>

          <div className="flex items-center gap-2">
            <span className="text-[10px] uppercase font-bold tracking-wider text-text-secondary">Severidade:</span>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm" className="h-8 border-border bg-bg-surface hover:bg-bg-hover">
                  {selectedSeverityLabel} <ChevronDown className="size-3.5 ml-2 text-text-muted" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent className="bg-bg-surface border-border">
                {severityOptions.map((opt) => (
                  <DropdownMenuItem key={opt.value} onClick={() => setSeverityFilter(opt.value)} className="hover:bg-bg-hover cursor-pointer">
                    {opt.label}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>

          <AlertTypeFilter value={typeFilter} onChange={setTypeFilter} />

          <div className="ml-auto flex items-center bg-bg-surface border border-border rounded-lg p-0.5">
            <Button variant={readFilter === "all" ? "default" : "ghost"} size="sm" onClick={() => setReadFilter("all")} className={`h-7 px-3 text-xs ${readFilter === "all" ? "bg-accent text-white" : "text-text-secondary"}`}>
              Todos
            </Button>
            <Button variant={readFilter === "unread" ? "default" : "ghost"} size="sm" onClick={() => setReadFilter("unread")} className={`h-7 px-3 text-xs ${readFilter === "unread" ? "bg-accent text-white" : "text-text-secondary"}`}>
              Não Lidos
            </Button>
          </div>
        </div>

        <TabsContent value={activeClientId === null ? "all" : String(activeClientId)} className="mt-0">
          {isAlertsError ? (
            <div className="flex flex-col items-center justify-center py-24 text-center bg-bg-card rounded-xl border border-border">
              <AlertTriangle className="mb-4 size-10 text-status-warn" />
              <h3 className="mb-2 text-xl font-semibold text-text-primary">Falha de Comunicação</h3>
              <p className="mb-6 text-sm text-text-secondary">Não foi possível carregar os logs de alerta.</p>
              <Button onClick={() => refetchAlerts()} className="bg-accent text-white hover:bg-accent/90">
                <RefreshCw className="size-4 mr-2" /> Reconectar
              </Button>
            </div>
          ) : (
            <AlertList alerts={alerts} isLoading={isLoadingAlerts} selectionMode={selectionMode} selectedIds={selectedIds} onToggleSelect={toggleSelect} />
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
