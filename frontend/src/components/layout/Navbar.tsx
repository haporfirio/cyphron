import { Link, NavLink, useNavigate } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { getUnreadCount } from "@/api/alerts";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ChevronDown, LogOut, Settings } from "lucide-react";
import { cn } from "@/lib/utils";
import CyphronLogo from "@/assets/cyphron_logo/CyphronLogo.tsx";

export function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const { data: unreadData } = useQuery({
    queryKey: ["alerts", "unread-count"],
    queryFn: getUnreadCount,
    refetchInterval: 60_000, // poll every 60 seconds
  });

  const unreadCount = unreadData?.count ?? 0;

  async function handleLogout() {
    await logout();
    navigate("/admin/login", { replace: true });
  }

  const userInitials = (user?.name ?? "Op")
    .split(" ")
    .map((w) => w[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      "relative px-3 py-1.5 text-sm font-medium transition-colors duration-150",
      isActive
        ? "text-white after:absolute after:bottom-0 after:left-3 after:right-3 after:h-[2px] after:bg-[#4d70ff]"
        : "text-[#8fa3b8] hover:text-white",
    );

  return (
    <nav
      className="fixed top-0 left-0 right-0 z-50 bg-[#0c1228]/90 border-b border-[rgba(140,160,220,0.07)]"
      style={{ height: "48px", backdropFilter: "blur(24px)", WebkitBackdropFilter: "blur(24px)" }}
    >
      <div className="mx-auto max-w-[1200px] h-full flex items-center justify-between px-8">
        {/* Left: Logo */}
        <Link to="/" className="logo-container flex items-center shrink-0">
          <CyphronLogo variant="icon" width={32} className="logo-icon" />
          <span style={{ fontSize: '16px', fontWeight: 500, letterSpacing: '4px', color: '#FFFFFF' }}>
            CYPHRON
          </span>
        </Link>

        {/* Center: Navigation */}
        <div className="flex items-center gap-1">
          <NavLink to="/" end className={navLinkClass}>
            Dashboard
          </NavLink>
          <NavLink to="/clientes" className={navLinkClass}>
            Clientes
          </NavLink>
          <NavLink to="/alertas" className={navLinkClass}>
            {({ isActive }) => (
              <span className="flex items-center gap-1.5">
                Alertas
                {unreadCount > 0 && (
                  <span
                    className={cn(
                      "inline-flex items-center justify-center min-w-[18px] h-[18px] px-1 text-[11px] font-medium rounded-full",
                      isActive
                        ? "bg-accent text-text-inverse"
                        : "bg-accent/20 text-accent",
                    )}
                  >
                    {unreadCount > 99 ? "99+" : unreadCount}
                  </span>
                )}
              </span>
            )}
          </NavLink>
          <NavLink to="/relatorios" className={navLinkClass}>
            Relatorios
          </NavLink>
        </div>

        {/* Right: User dropdown */}
        <div className="flex items-center">
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="text-[#8fa3b8] hover:text-white gap-2">
                <span
                  className="inline-flex items-center justify-center rounded-full text-[11px] font-medium"
                  style={{
                    width: "30px",
                    height: "30px",
                    backgroundColor: "rgba(140, 160, 220, 0.10)",
                    color: "#8fa3b8",
                    border: "1px solid rgba(140, 160, 220, 0.13)",
                  }}
                >
                  {userInitials}
                </span>
                {user?.name ?? "Operador"}
                <ChevronDown className="size-3" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem asChild>
                <Link to="/configuracoes" className="flex items-center gap-2">
                  <Settings className="size-4" />
                  Configuracoes
                </Link>
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={handleLogout} className="flex items-center gap-2">
                <LogOut className="size-4" />
                Sair
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>
    </nav>
  );
}
