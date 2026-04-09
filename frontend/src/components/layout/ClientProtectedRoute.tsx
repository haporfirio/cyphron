import type { ReactNode } from "react";
import { Navigate } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { useClientAuth } from "@/hooks/useClientAuth";
import { useClientAuthStore } from "@/stores/clientAuthStore";
import { getBillingInfo } from "@/api/client-dashboard";
import { Skeleton } from "@/components/ui/skeleton";

interface ClientProtectedRouteProps {
  children: ReactNode;
}

export function ClientProtectedRoute({ children }: ClientProtectedRouteProps) {
  useClientAuth();

  const { isAuthenticated, isLoading } = useClientAuthStore();

  const { data: billing } = useQuery({
    queryKey: ["client-billing-gate"],
    queryFn: getBillingInfo,
    enabled: isAuthenticated,
    staleTime: 5 * 60 * 1000,
    retry: false,
  });

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#080C14]">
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

  // D-12: Check subscription status -- redirect if inactive past grace
  // "none" means no subscription yet -- allow access (D-14)
  if (billing && billing.status !== "none") {
    const isInactive = billing.status === "canceled" || billing.status === "unpaid";
    // Trust the backend's status determination which considers grace_expires_at
    if (isInactive) {
      return <Navigate to="/dashboard/assinatura-inativa" replace />;
    }
  }

  return <>{children}</>;
}
