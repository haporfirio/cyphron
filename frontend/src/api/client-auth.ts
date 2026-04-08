import { supabase } from "@/lib/supabase"

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8080"

interface SignupData {
  email: string
  password: string
  name: string
  companyName: string
}

interface SignupResponse {
  message: string
  client_id: number
  email: string
}

interface ClientUser {
  id: number
  email: string
  name: string
  client_id: number
  role: string
  company_name: string
}

/**
 * Signup: calls backend proxy which creates DB records + Supabase Auth user atomically.
 * Per D-02: backend handles atomic creation, not frontend.
 */
export async function clientSignup(data: SignupData): Promise<SignupResponse> {
  const response = await fetch(`${API_BASE}/api/client/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: data.email,
      password: data.password,
      name: data.name,
      company_name: data.companyName,
    }),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Signup failed" }))
    throw new Error(error.detail || "Signup failed")
  }

  return response.json()
}

/**
 * Get authenticated client API helper.
 * Adds Bearer token from current Supabase session.
 */
export async function clientApiClient<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const {
    data: { session },
  } = await supabase.auth.getSession()

  if (!session?.access_token) {
    throw new Error("Not authenticated")
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${session.access_token}`,
      ...options.headers,
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }))
    throw new Error(error.detail || "Request failed")
  }

  return response.json()
}

/**
 * Get current authenticated client user info.
 */
export async function getClientMe(): Promise<ClientUser> {
  return clientApiClient<ClientUser>("/api/client/auth/me")
}
