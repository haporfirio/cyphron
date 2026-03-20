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
