import { Link, NavLink, useNavigate } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { getUnreadCount } from "@/api/alerts";
import { Button } from "@/components/ui/button";
import { LogOut } from "lucide-react";
import { cn } from "@/lib/utils";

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
    navigate("/login", { replace: true });
  }

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    cn(
      "relative px-3 py-1.5 text-sm font-medium transition-colors rounded-md",
      isActive
        ? "text-text-primary after:absolute after:bottom-0 after:left-3 after:right-3 after:h-0.5 after:bg-accent after:rounded-full"
        : "text-text-muted hover:text-text-primary hover:bg-bg-hover",
    );

  return (
    <nav
      className="fixed top-0 left-0 right-0 z-50 h-14 bg-bg-card border-b border-border"
      style={{ height: "56px" }}
    >
      <div className="mx-auto max-w-[1200px] h-full flex items-center justify-between px-8">
        {/* Left: Logo */}
        <Link
          to="/"
          className="text-xl font-semibold text-text-primary hover:text-accent transition-colors"
        >
          Cyphron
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
        </div>

        {/* Right: User + Logout */}
        <div className="flex items-center gap-3">
          {user && (
            <span className="text-sm text-text-muted">{user.name}</span>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={handleLogout}
            className="text-text-muted hover:text-text-primary gap-1.5"
          >
            <LogOut className="size-4" />
            Sair
          </Button>
        </div>
      </div>
    </nav>
  );
}
