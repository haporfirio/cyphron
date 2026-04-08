import { apiClient } from "@/lib/api-client";
import type {
  ValidateTokenResponse,
  ActivateAccountRequest,
  ActivateAccountResponse,
  CreateInvitationRequest,
  CreateInvitationResponse,
} from "@/types";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8080";

/** Validate invitation token (public, no auth). */
export async function validateToken(token: string): Promise<ValidateTokenResponse> {
  const res = await fetch(
    `${API_BASE}/api/client/auth/validate-token?token=${encodeURIComponent(token)}`,
    { credentials: "include" },
  );
  if (!res.ok) throw new Error("Erro ao validar token");
  return res.json();
}

/** Activate account with invitation token (public, no auth). */
export async function activateAccount(data: ActivateAccountRequest): Promise<ActivateAccountResponse> {
  const res = await fetch(`${API_BASE}/api/client/auth/activate`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: "Erro ao ativar conta" }));
    throw new Error(body.detail || "Erro ao ativar conta");
  }
  return res.json();
}

/** Create invitation (operator auth, sends cookie). */
export async function createInvitation(data: CreateInvitationRequest): Promise<CreateInvitationResponse> {
  return apiClient<CreateInvitationResponse>("/api/admin/invitations/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}
