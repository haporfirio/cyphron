import { Outlet, NavLink, useNavigate } from "react-router";
import { supabase } from "@/lib/supabase";
import { useClientAuthStore } from "@/stores/clientAuthStore";
import { getClientMe } from "@/api/client-auth";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutDashboard,
  Bell,
  FileText,
  Settings,
  LogOut,
  BrainCircuit,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

const navItems = [
  { to: "/dashboard", label: "Vis\u00e3o Geral", icon: LayoutDashboard, end: true },
  { to: "/dashboard/alertas", label: "Alertas", icon: Bell },
  { to: "/dashboard/vulnerabilidades", label: "Vulnerabilidades", icon: ShieldAlert },
  { to: "/dashboard/resumos-ai", label: "Resumos AI", icon: BrainCircuit },
  { to: "/dashboard/lgpd", label: "LGPD", icon: ShieldCheck },
  { to: "/dashboard/relatorios", label: "Relat\u00f3rios", icon: FileText },
  { to: "/dashboard/configuracoes", label: "Configura\u00e7\u00f5es", icon: Settings, dataTour: "settings" as const },
];

export function DashboardLayout() {
  const navigate = useNavigate();
  const { isAuthenticated } = useClientAuthStore();
  const { data: clientUser } = useQuery({
    queryKey: ["client-me"],
    queryFn: getClientMe,
    enabled: isAuthenticated,
    staleTime: 10 * 60 * 1000, // 10 min
  });

  async function handleLogout() {
    await supabase.auth.signOut();
    navigate("/login", { replace: true });
  }

  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-64 bg-[#030712] border-r border-white/5 h-screen fixed flex flex-col z-30">
        {/* Logo */}
        <div className="flex items-center gap-2 h-16 px-6 border-b border-white/5 shrink-0">
          <img src={logoIcon} alt="Cyphron" className="h-7 w-7" />
          <span className="font-bold text-lg text-[#F8FAFC]" style={{ fontFamily: "'Rajdhani', sans-serif" }}>Cyphron</span>
        </div>

        {/* Navigation */}
        <nav className="flex flex-col gap-1 p-4 flex-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              {...("dataTour" in item && item.dataTour ? { "data-tour": item.dataTour } : {})}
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
              {clientUser?.company_name?.[0]?.toUpperCase() || "C"}
            </div>
            <div className="min-w-0">
              <p className="text-sm text-white font-medium truncate">
                {clientUser?.company_name || "Carregando..."}
              </p>
              <p className="text-xs text-gray-500 truncate">
                {clientUser?.email || ""}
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
      <main className="ml-64 bg-[#080C14] min-h-screen w-full">
        <div className="p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
