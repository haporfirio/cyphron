import type { ReactNode } from "react";
import { Navigate } from "react-router";
import { useClientAuth } from "@/hooks/useClientAuth";
import { useClientAuthStore } from "@/stores/clientAuthStore";
import { Skeleton } from "@/components/ui/skeleton";

interface ClientProtectedRouteProps {
  children: ReactNode;
}

export function ClientProtectedRoute({ children }: ClientProtectedRouteProps) {
  useClientAuth(); // starts session listener + initial check

  const { isAuthenticated, isLoading } = useClientAuthStore();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0A1024]">
        <div className="flex flex-col items-center gap-4 w-full max-w-[400px] px-4">
          <Skeleton className="h-8 w-32 bg-white/5" />
          <Skeleton className="h-4 w-48 bg-white/5" />
          <Skeleton className="h-64 w-full bg-white/5 rounded-xl" />
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}
