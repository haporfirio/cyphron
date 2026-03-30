import { apiClient } from "@/lib/api-client";
import type { LoginRequest, LoginResponse, User } from "@/types";

export function login(data: LoginRequest): Promise<LoginResponse> {
  return apiClient<LoginResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function logout(): Promise<void> {
  return apiClient<void>("/api/auth/session", {
    method: "DELETE",
  });
}

export function getMe(): Promise<User> {
  return apiClient<User>("/api/auth/me");
}

export function forgotPassword(email: string): Promise<void> {
  return apiClient<void>("/api/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function resetPassword(
  token: string,
  newPassword: string,
): Promise<void> {
  return apiClient<void>("/api/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({ token, new_password: newPassword }),
  });
}

export function changePassword(
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  return apiClient<void>("/api/auth/change-password", {
    method: "PUT",
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
}
