import { useCallback, useEffect } from "react";
import { useAuthStore } from "@/stores/authStore";
import * as authApi from "@/api/auth";
import { supabase } from "@/lib/supabase";
import type { LoginRequest } from "@/types";

export function useAuth() {
  const { user, isAuthenticated, isLoading, setUser, logout: clearAuth } =
    useAuthStore();

  // Phase 18-07 D-07: session check via Supabase Auth (replaces legacy
  // bcrypt /api/auth/me which no longer accepts Supabase JWTs).
  useEffect(() => {
    supabase.auth.getUser().then(({ data, error }) => {
      if (error || !data.user) {
        setUser(null);
        return;
      }
      const u = data.user;
      const metaName = (u.user_metadata as { name?: string } | null)?.name;
      setUser({
        id: 0,
        email: u.email ?? "",
        name: metaName ?? u.email?.split("@")[0] ?? "Operador",
      });
    });
  }, [setUser]);

  const login = useCallback(
    async (data: LoginRequest) => {
      const response = await authApi.login(data);
      setUser(response.user);
      return response;
    },
    [setUser],
  );

  const logout = useCallback(async () => {
    await supabase.auth.signOut();
    clearAuth();
  }, [clearAuth]);

  return { user, isAuthenticated, isLoading, login, logout };
}
