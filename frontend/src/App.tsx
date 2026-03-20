import { Routes, Route } from "react-router";
import { AppShell } from "@/components/layout/AppShell";
import { LoginPage } from "@/pages/LoginPage";
import { ForgotPasswordPage } from "@/pages/ForgotPasswordPage";
import { ResetPasswordPage } from "@/pages/ResetPasswordPage";

// Placeholder pages -- real content comes in Plan 04
function DashboardPage() {
  return (
    <h1 className="text-xl font-semibold text-text-primary">Dashboard</h1>
  );
}

function ClientsPage() {
  return (
    <h1 className="text-xl font-semibold text-text-primary">Clientes</h1>
  );
}

function AlertsPage() {
  return (
    <h1 className="text-xl font-semibold text-text-primary">Alertas</h1>
  );
}

function AlertDetailPage() {
  return (
    <h1 className="text-xl font-semibold text-text-primary">
      Detalhe do Alerta
    </h1>
  );
}

function App() {
  return (
    <Routes>
      {/* Public auth routes -- no AppShell */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      {/* Protected routes -- wrapped in AppShell */}
      <Route element={<AppShell />}>
        <Route index element={<DashboardPage />} />
        <Route path="/clientes" element={<ClientsPage />} />
        <Route path="/alertas" element={<AlertsPage />} />
        <Route path="/alertas/:id" element={<AlertDetailPage />} />
      </Route>
    </Routes>
  );
}

export default App;
