import { Outlet, NavLink, useNavigate } from "react-router";
import { supabase } from "@/lib/supabase";
import { useClientAuthStore } from "@/stores/clientAuthStore";
import {
  LayoutDashboard,
  Bell,
  FileText,
  Settings,
  LogOut,
} from "lucide-react";
import LogoHorizontal from "@/assets/cyphron_logo/logo-horizontal.svg";

const navItems = [
  { to: "/dashboard", label: "Vis\u00e3o Geral", icon: LayoutDashboard, end: true },
  // Routes below will be enabled as pages are implemented
  // { to: "/dashboard/alertas", label: "Alertas", icon: Bell },
  // { to: "/dashboard/relatorios", label: "Relatórios", icon: FileText },
  // { to: "/dashboard/configuracoes", label: "Configurações", icon: Settings },
];

export function DashboardLayout() {
  const navigate = useNavigate();
  const { session } = useClientAuthStore();

  async function handleLogout() {
    await supabase.auth.signOut();
    navigate("/login", { replace: true });
  }

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-64 bg-[#030712] border-r border-white/5 h-screen fixed flex flex-col z-30">
        {/* Logo */}
        <div className="flex items-center h-16 px-6 border-b border-white/5 shrink-0">
          <img
            src={LogoHorizontal}
            alt="Cyphron"
            className="h-6 w-auto"
          />
        </div>

        {/* Navigation */}
        <nav className="flex flex-col gap-1 p-4 flex-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#0066FF]/10 text-[#0066FF] border-r-2 border-[#0066FF]"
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
            <div className="size-9 rounded-full bg-[#0066FF]/20 flex items-center justify-center text-[#0066FF] text-sm font-bold shrink-0">
              C
            </div>
            <div className="min-w-0">
              <p className="text-sm text-white font-medium truncate">
                {session?.user?.user_metadata?.company_name ?? "Minha Empresa"}
              </p>
              <p className="text-xs text-gray-500 truncate">
                {session?.user?.email ?? ""}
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
      <main className="ml-64 bg-[#0A1024] min-h-screen w-full">
        <div className="p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
