import { useCallback, useEffect } from "react";
import { useAuthStore } from "@/stores/authStore";
import * as authApi from "@/api/auth";
import type { LoginRequest } from "@/types";

export function useAuth() {
  const { user, isAuthenticated, isLoading, setUser, logout: clearAuth } =
    useAuthStore();

  // Check session on mount (supports refresh persistence -- AUTH-02)
  useEffect(() => {
    authApi
      .getMe()
      .then((user) => setUser(user))
      .catch(() => setUser(null));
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
    await authApi.logout();
    clearAuth();
  }, [clearAuth]);

  return { user, isAuthenticated, isLoading, login, logout };
}
