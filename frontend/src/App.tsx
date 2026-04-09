import { Routes, Route, Navigate } from "react-router";
import { Toaster } from "@/components/ui/sonner";
import { AppShell } from "@/components/layout/AppShell";
import { LoginPage } from "@/pages/LoginPage";
import { ForgotPasswordPage } from "@/pages/ForgotPasswordPage";
import { ResetPasswordPage } from "@/pages/ResetPasswordPage";
import { ClientLoginPage } from "@/pages/client/ClientLoginPage";
import { ClientResetPasswordPage } from "@/pages/client/ClientResetPasswordPage";
import { ActivatePage } from "@/pages/client/ActivatePage";
import { LandingPage } from "@/pages/LandingPage";
import { ClientProtectedRoute } from "@/components/layout/ClientProtectedRoute";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { AdminLayout } from "@/layouts/AdminLayout";
import { AdminMetrics } from "@/pages/admin/AdminMetrics";
import { AdminClients } from "@/pages/admin/AdminClients";
import { AdminPlans } from "@/pages/admin/AdminPlans";
import { AdminSystemHealth } from "@/pages/admin/AdminSystemHealth";
import { Overview } from "@/pages/dashboard/Overview";
import { AlertsPage as ClientAlertsPage } from "@/pages/dashboard/AlertsPage";
import { ClientReportsPage } from "@/pages/dashboard/ReportsPage";
import { LGPDPage } from "@/pages/dashboard/LGPDPage";
import { AISummariesPage } from "@/pages/dashboard/AISummariesPage";
import { ClientSettingsPage } from "@/pages/dashboard/SettingsPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ClientsPage } from "@/pages/ClientsPage";
import { AlertsPage } from "@/pages/AlertsPage";
import { AlertDetailPage } from "@/pages/AlertDetailPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SubscriptionInactivePage } from "@/pages/SubscriptionInactive";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";

function App() {
  return (
    <>
    <Toaster />
    <Routes>
      {/* Operator auth routes -- /admin/* prefix per D-05 */}
      <Route path="/admin/login" element={<LoginPage />} />
      <Route path="/admin/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/admin/reset-password" element={<ResetPasswordPage />} />

      {/* Client auth routes -- public paths per D-05 */}
      <Route path="/login" element={<ClientLoginPage />} />
      <Route path="/signup" element={<Navigate to="/login" replace />} />
      <Route path="/reset-password" element={<ClientResetPasswordPage />} />

      {/* Activation page -- invite-only per D-01/D-03 */}
      <Route path="/activate/:token" element={<ActivatePage />} />

      {/* Landing page */}
      <Route index element={<LandingPage />} />

      {/* Subscription inactive -- standalone page, no sidebar */}
      <Route path="/dashboard/assinatura-inativa" element={<SubscriptionInactivePage />} />

      {/* Client dashboard -- sidebar layout, protected by Supabase auth */}
      <Route path="/dashboard" element={<ClientProtectedRoute><DashboardLayout /></ClientProtectedRoute>}>
        <Route index element={<Overview />} />
        <Route path="alertas" element={<ClientAlertsPage />} />
        <Route path="resumos-ai" element={<AISummariesPage />} />
        <Route path="lgpd" element={<LGPDPage />} />
        <Route path="relatorios" element={<ClientReportsPage />} />
        <Route path="configuracoes" element={<ClientSettingsPage />} />
      </Route>

      {/* Admin panel -- sidebar layout per D-01 */}
      <Route path="/admin" element={<ProtectedRoute><AdminLayout /></ProtectedRoute>}>
        <Route index element={<Navigate to="/admin/metricas" replace />} />
        <Route path="metricas" element={<AdminMetrics />} />
        <Route path="clientes" element={<AdminClients />} />
        <Route path="planos" element={<AdminPlans />} />
        <Route path="sistema" element={<AdminSystemHealth />} />
      </Route>

      {/* Operator protected routes -- wrapped in AppShell */}
      <Route element={<AppShell />}>
        <Route path="/admin/dashboard" element={<DashboardPage />} />
        <Route path="/clientes" element={<ClientsPage />} />
        <Route path="/alertas" element={<AlertsPage />} />
        <Route path="/alertas/:id" element={<AlertDetailPage />} />
        <Route path="/relatorios" element={<ReportsPage />} />
        <Route path="/configuracoes" element={<SettingsPage />} />
      </Route>
    </Routes>
    </>
  );
}

export default App;
