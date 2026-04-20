import { Routes, Route, Navigate } from "react-router";
import { Toaster } from "@/components/ui/sonner";
import { LoginPage } from "@/pages/LoginPage";
import { ForgotPasswordPage } from "@/pages/ForgotPasswordPage";
import { ResetPasswordPage } from "@/pages/ResetPasswordPage";
import { ClientLoginPage } from "@/pages/client/ClientLoginPage";
import { ClientResetPasswordPage } from "@/pages/client/ClientResetPasswordPage";
import { ActivatePage } from "@/pages/client/ActivatePage";
import { LandingPage } from "@/pages/LandingPage";
import { TermsPage } from "@/pages/legal/TermsPage";
import { PrivacyPage } from "@/pages/legal/PrivacyPage";
import { ClientProtectedRoute } from "@/components/layout/ClientProtectedRoute";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { AdminLayout } from "@/layouts/AdminLayout";
import { AdminMetrics } from "@/pages/admin/AdminMetrics";
import { AdminClients } from "@/pages/admin/AdminClients";
import { AdminClientDetail } from "@/pages/admin/AdminClientDetail";
import { AdminPlans } from "@/pages/admin/AdminPlans";
import { AdminReports } from "@/pages/admin/AdminReports";
import { AdminSystemHealth } from "@/pages/admin/AdminSystemHealth";
import { MfaEnrollPage } from "@/pages/admin/MfaEnrollPage";
import { MfaChallengePage } from "@/pages/admin/MfaChallengePage";
import { Overview } from "@/pages/dashboard/Overview";
import { AlertsPage as ClientAlertsPage } from "@/pages/dashboard/AlertsPage";
import { Vulnerabilities } from "@/pages/dashboard/Vulnerabilities";
import { ClientReportsPage } from "@/pages/dashboard/ReportsPage";
import { LGPDPage } from "@/pages/dashboard/LGPDPage";
import { AISummariesPage } from "@/pages/dashboard/AISummariesPage";
import { HelpPage } from "@/pages/dashboard/HelpPage";
import { ClientSettingsPage } from "@/pages/dashboard/SettingsPage";
import { SettingsPage } from "@/pages/SettingsPage";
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

      {/* Admin MFA routes (Phase 18) -- NOT inside ProtectedRoute: user is
          AAL1 (password OK, MFA pending). Gating lives inside each page via
          supabase.auth.mfa.getAuthenticatorAssuranceLevel(). */}
      <Route path="/admin/mfa/enroll" element={<MfaEnrollPage />} />
      <Route path="/admin/mfa/challenge" element={<MfaChallengePage />} />

      {/* Client auth routes -- public paths per D-05 */}
      <Route path="/login" element={<ClientLoginPage />} />
      <Route path="/signup" element={<Navigate to="/login" replace />} />
      <Route path="/reset-password" element={<ClientResetPasswordPage />} />

      {/* Activation page -- invite-only per D-01/D-03 */}
      <Route path="/activate/:token" element={<ActivatePage />} />

      {/* Landing page */}
      <Route index element={<LandingPage />} />

      {/* Legal pages -- public, LGPD compliance */}
      <Route path="/termos" element={<TermsPage />} />
      <Route path="/privacidade" element={<PrivacyPage />} />

      {/* Subscription inactive -- standalone page, no sidebar */}
      <Route path="/dashboard/assinatura-inativa" element={<SubscriptionInactivePage />} />

      {/* Client dashboard -- sidebar layout, protected by Supabase auth */}
      <Route path="/dashboard" element={<ClientProtectedRoute><DashboardLayout /></ClientProtectedRoute>}>
        <Route index element={<Overview />} />
        <Route path="alertas" element={<ClientAlertsPage />} />
        <Route path="vulnerabilidades" element={<Vulnerabilities />} />
        <Route path="resumos-ai" element={<AISummariesPage />} />
        <Route path="lgpd" element={<LGPDPage />} />
        <Route path="relatorios" element={<ClientReportsPage />} />
        <Route path="ajuda" element={<HelpPage />} />
        <Route path="configuracoes" element={<ClientSettingsPage />} />
      </Route>

      {/* Admin panel -- sidebar layout per D-01 */}
      <Route path="/admin" element={<ProtectedRoute><AdminLayout /></ProtectedRoute>}>
        <Route index element={<Navigate to="/admin/metricas" replace />} />
        <Route path="metricas" element={<AdminMetrics />} />
        <Route path="clientes" element={<AdminClients />} />
        <Route path="clientes/:id" element={<AdminClientDetail />} />
        <Route path="planos" element={<AdminPlans />} />
        <Route path="relatorios" element={<AdminReports />} />
        <Route path="sistema" element={<AdminSystemHealth />} />
        <Route path="configuracoes" element={<SettingsPage />} />
        {/* Catch-all: redirect unknown /admin/* paths to metricas */}
        <Route path="*" element={<Navigate to="/admin/metricas" replace />} />
      </Route>

      {/* Legacy redirects -- send old bookmarks to new admin panel */}
      <Route path="/admin/dashboard" element={<Navigate to="/admin/metricas" replace />} />
      <Route path="/clientes" element={<Navigate to="/admin/clientes" replace />} />
      <Route path="/alertas" element={<Navigate to="/admin/metricas" replace />} />
      <Route path="/relatorios" element={<Navigate to="/admin/metricas" replace />} />
      <Route path="/configuracoes" element={<Navigate to="/admin/configuracoes" replace />} />
    </Routes>
    </>
  );
}

export default App;

// CD verify 17-05 (Phase 17 final E2E)
