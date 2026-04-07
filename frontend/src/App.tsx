import { Routes, Route } from "react-router";
import { Toaster } from "@/components/ui/sonner";
import { AppShell } from "@/components/layout/AppShell";
import { LoginPage } from "@/pages/LoginPage";
import { ForgotPasswordPage } from "@/pages/ForgotPasswordPage";
import { ResetPasswordPage } from "@/pages/ResetPasswordPage";
import { ClientLoginPage } from "@/pages/client/ClientLoginPage";
import { ClientSignupPage } from "@/pages/client/ClientSignupPage";
import { ClientResetPasswordPage } from "@/pages/client/ClientResetPasswordPage";
import { LandingPage } from "@/pages/LandingPage";
import { ClientProtectedRoute } from "@/components/layout/ClientProtectedRoute";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { Overview } from "@/pages/dashboard/Overview";
import { DashboardPage } from "@/pages/DashboardPage";
import { ClientsPage } from "@/pages/ClientsPage";
import { AlertsPage } from "@/pages/AlertsPage";
import { AlertDetailPage } from "@/pages/AlertDetailPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { ReportsPage } from "@/pages/ReportsPage";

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
      <Route path="/signup" element={<ClientSignupPage />} />
      <Route path="/reset-password" element={<ClientResetPasswordPage />} />

      {/* Landing page */}
      <Route index element={<LandingPage />} />

      {/* Client dashboard -- sidebar layout, protected by Supabase auth */}
      <Route path="/dashboard" element={<ClientProtectedRoute><DashboardLayout /></ClientProtectedRoute>}>
        <Route index element={<Overview />} />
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
