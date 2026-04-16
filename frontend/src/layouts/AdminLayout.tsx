import { Outlet, NavLink, useNavigate } from "react-router";
import { useAuthStore } from "@/stores/authStore";
import { useAuth } from "@/hooks/useAuth";
import { apiClient } from "@/lib/api-client";
import {
  BarChart3,
  Users,
  CreditCard,
  Activity,
  Settings,
  LogOut,
  FileText,
} from "lucide-react";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

// Phase 14-03 D-15: added /admin/relatorios nav item to restore operator
// access to the report generation flow (mounts orphan components).
const navItems = [
  { to: "/admin/metricas", label: "Métricas", icon: BarChart3 },
  { to: "/admin/clientes", label: "Clientes", icon: Users },
  { to: "/admin/planos", label: "Planos", icon: CreditCard },
  { to: "/admin/relatorios", label: "Relatórios", icon: FileText },
  { to: "/admin/sistema", label: "Sistema", icon: Activity },
  { to: "/admin/configuracoes", label: "Configurações", icon: Settings },
];

export function AdminLayout() {
  const navigate = useNavigate();
  const { user } = useAuthStore();

  // Session check on mount (same pattern as AppShell)
  useAuth();

  async function handleLogout() {
    await apiClient("/api/auth/session", { method: "DELETE" });
    useAuthStore.getState().logout();
    navigate("/admin/login", { replace: true });
  }

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-60 bg-[#030712] border-r border-white/5 h-screen fixed flex flex-col z-30">
        {/* Logo + Admin badge */}
        <div className="flex items-center gap-2 h-16 px-6 border-b border-white/5 shrink-0">
          <img src={logoIcon} alt="Cyphron" className="h-7 w-7" />
          <span className="font-bold text-lg text-[#F8FAFC]" style={{ fontFamily: "'Rajdhani', sans-serif" }}>Cyphron</span>
          <span className="bg-[#00C853]/20 text-[#00C853] text-xs px-2 py-0.5 rounded font-medium">
            Admin
          </span>
        </div>

        {/* Navigation */}
        <nav className="flex flex-col gap-1 p-4 flex-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#00C853]/10 text-[#00C853] border-r-2 border-[#00C853]"
                    : "text-gray-400 hover:bg-white/5 hover:text-gray-200"
                }`
              }
            >
              <item.icon className="size-[18px] shrink-0" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className="border-t border-white/5 p-4 shrink-0">
          <div className="flex items-center gap-3 mb-3">
            <div className="size-9 rounded-full bg-[#00C853]/20 flex items-center justify-center text-[#00C853] text-sm font-bold shrink-0">
              {user?.name?.[0]?.toUpperCase() || "A"}
            </div>
            <div className="min-w-0">
              <p className="text-sm text-white font-medium truncate">
                {user?.name || "Operador"}
              </p>
              <p className="text-xs text-gray-500 truncate">
                {user?.email || ""}
              </p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center gap-2 w-full px-3 py-2 rounded-lg text-sm text-gray-400 hover:bg-white/5 hover:text-red-400 transition-colors"
          >
            <LogOut className="size-4" />
            Sair
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="ml-60 bg-[#080C14] min-h-screen w-full">
        <div className="p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
