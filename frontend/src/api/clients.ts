import { apiClient } from "@/lib/api-client";
import type {
  Client,
  ClientCreateRequest,
  ClientListItem,
  ClientUpdateRequest,
} from "@/types";

export function listClients(): Promise<ClientListItem[]> {
  return apiClient<ClientListItem[]>("/api/clients/");
}

export function getClient(id: number): Promise<Client> {
  return apiClient<Client>(`/api/clients/${id}`);
}

export function createClient(data: ClientCreateRequest): Promise<Client> {
  return apiClient<Client>("/api/clients/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateClient(
  id: number,
  data: ClientUpdateRequest,
): Promise<Client> {
  return apiClient<Client>(`/api/clients/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export function deleteClient(id: number): Promise<void> {
  return apiClient<void>(`/api/clients/${id}`, {
    method: "DELETE",
  });
}

// Phase 3: API Key management

export async function generateApiKey(
  clientId: number,
): Promise<{ api_key: string }> {
  return apiClient<{ api_key: string }>(`/api/clients/${clientId}/api-key`, {
    method: "POST",
  });
}

export async function regenerateApiKey(
  clientId: number,
): Promise<{ api_key: string }> {
  return apiClient<{ api_key: string }>(
    `/api/clients/${clientId}/api-key/regenerate`,
    { method: "POST" },
  );
}

// Phase 3: Cloudflare token

export async function validateCfToken(
  clientId: number,
  token: string,
): Promise<{ valid: boolean }> {
  return apiClient<{ valid: boolean }>(
    `/api/clients/${clientId}/cloudflare/validate`,
    {
      method: "POST",
      body: JSON.stringify({ token }),
    },
  );
}

export async function removeCfToken(clientId: number): Promise<void> {
  return apiClient<void>(`/api/clients/${clientId}/cloudflare`, {
    method: "DELETE",
  });
}

// Phase 3: Expected countries

export async function updateExpectedCountries(
  clientId: number,
  countries: string[],
): Promise<void> {
  return apiClient<void>(`/api/clients/${clientId}/countries`, {
    method: "PUT",
    body: JSON.stringify({ countries }),
  });
}

// Phase 8: Onboarding wizard

export interface EndpointValidation {
  reachable: boolean;
  status_code: number | null;
  error: string | null;
}

export async function validateEndpoint(url: string): Promise<EndpointValidation> {
  return apiClient<EndpointValidation>("/api/clients/validate-endpoint", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function activateClient(clientId: number): Promise<{ setup_status: string }> {
  return apiClient<{ setup_status: string }>(`/api/clients/${clientId}/activate`, {
    method: "POST",
  });
}
