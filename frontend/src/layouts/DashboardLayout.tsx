import { useEffect, useState } from "react";
import { Outlet, NavLink, useNavigate, useLocation } from "react-router";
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
  HelpCircle,
  Menu,
  X,
} from "lucide-react";
import logoIcon from "@/assets/cyphron_logo/logo-icon.svg";

const navItems = [
  { to: "/dashboard", label: "Vis\u00e3o Geral", icon: LayoutDashboard, end: true },
  { to: "/dashboard/alertas", label: "Alertas", icon: Bell },
  { to: "/dashboard/vulnerabilidades", label: "Vulnerabilidades", icon: ShieldAlert },
  { to: "/dashboard/resumos-ai", label: "Resumos AI", icon: BrainCircuit },
  { to: "/dashboard/lgpd", label: "LGPD", icon: ShieldCheck },
  { to: "/dashboard/relatorios", label: "Relat\u00f3rios", icon: FileText },
  { to: "/dashboard/ajuda", label: "Ajuda", icon: HelpCircle },
  { to: "/dashboard/configuracoes", label: "Configura\u00e7\u00f5es", icon: Settings, dataTour: "settings" as const },
];

export function DashboardLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated } = useClientAuthStore();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const { data: clientUser } = useQuery({
    queryKey: ["client-me"],
    queryFn: getClientMe,
    enabled: isAuthenticated,
    staleTime: 10 * 60 * 1000,
  });

  // Close drawer on route change
  useEffect(() => {
    setDrawerOpen(false);
  }, [location.pathname]);

  // Lock body scroll when drawer is open (mobile)
  useEffect(() => {
    if (drawerOpen) {
      document.body.style.overflow = "hidden";
      return () => {
        document.body.style.overflow = "";
      };
    }
  }, [drawerOpen]);

  async function handleLogout() {
    await supabase.auth.signOut();
    navigate("/login", { replace: true });
  }

  const currentNavLabel =
    navItems.find((item) =>
      item.end
        ? location.pathname === item.to
        : location.pathname.startsWith(item.to) && item.to !== "/dashboard",
    )?.label ?? "Vis\u00e3o Geral";

  return (
    <div className="min-h-screen bg-[#080C14]">
      {/* Mobile top bar — visible only below lg */}
      <div className="lg:hidden sticky top-0 z-40 flex items-center justify-between h-14 px-4 bg-[#030712]/95 backdrop-blur-md border-b border-white/5">
        <button
          type="button"
          onClick={() => setDrawerOpen(true)}
          aria-label="Abrir menu"
          className="inline-flex items-center justify-center size-11 -ml-2 rounded-lg text-gray-300 hover:bg-white/5 active:bg-white/10 transition-colors"
        >
          <Menu className="size-5" />
        </button>
        <div className="flex items-center gap-2">
          <img src={logoIcon} alt="Cyphron" className="h-6 w-6" />
          <span
            className="font-bold text-base text-[#F8FAFC] tracking-tight"
            style={{ fontFamily: "'Rajdhani', sans-serif" }}
          >
            {currentNavLabel}
          </span>
        </div>
        <div className="size-11" aria-hidden />
      </div>

      {/* Backdrop (mobile drawer) */}
      {drawerOpen && (
        <button
          type="button"
          aria-label="Fechar menu"
          onClick={() => setDrawerOpen(false)}
          className="lg:hidden fixed inset-0 z-40 bg-black/60 backdrop-blur-sm animate-in fade-in duration-200"
        />
      )}

      {/* Sidebar */}
      <aside
        className={[
          "fixed z-50 top-0 left-0 h-screen w-72 bg-[#030712] border-r border-white/5 flex flex-col",
          "transition-transform duration-300 ease-out will-change-transform",
          drawerOpen ? "translate-x-0" : "-translate-x-full",
          "lg:translate-x-0 lg:w-64",
        ].join(" ")}
      >
        {/* Logo + close (mobile) */}
        <div className="flex items-center justify-between h-16 px-6 border-b border-white/5 shrink-0">
          <div className="flex items-center gap-2">
            <img src={logoIcon} alt="Cyphron" className="h-7 w-7" />
            <span
              className="font-bold text-lg text-[#F8FAFC]"
              style={{ fontFamily: "'Rajdhani', sans-serif" }}
            >
              Cyphron
            </span>
          </div>
          <button
            type="button"
            onClick={() => setDrawerOpen(false)}
            aria-label="Fechar menu"
            className="lg:hidden inline-flex items-center justify-center size-10 -mr-2 rounded-lg text-gray-400 hover:bg-white/5 transition-colors"
          >
            <X className="size-5" />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex flex-col gap-1 p-4 flex-1 overflow-y-auto">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              {...("dataTour" in item && item.dataTour
                ? { "data-tour": item.dataTour }
                : {})}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-3 rounded-lg text-sm font-medium transition-colors min-h-[44px] ${
                  isActive
                    ? "bg-[#84FF00]/10 text-[#84FF00] border-r-2 border-[#84FF00]"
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
            <div className="size-9 rounded-full bg-[#84FF00]/20 flex items-center justify-center text-[#84FF00] text-sm font-bold shrink-0">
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
            className="flex items-center gap-2 w-full px-3 py-2.5 min-h-[44px] rounded-lg text-sm text-gray-400 hover:bg-white/5 hover:text-red-400 transition-colors"
          >
            <LogOut className="size-4" />
            Sair
          </button>
        </div>
      </aside>

      {/* Main content */}
      <main className="lg:ml-64 min-h-screen">
        <div className="px-4 py-6 md:px-6 md:py-8 lg:px-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
