import { supabase } from "./supabase";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function normalizePath(path: string): string {
  // Ensure trailing slash on base path (before query string) to avoid
  // FastAPI 307 redirects that strip CORS headers on cross-origin
  // fetches with credentials (Chrome Origin=null quirk on redirect).
  const [base, query] = path.split("?");
  const withSlash = base.endsWith("/") ? base : `${base}/`;
  return query === undefined ? withSlash : `${withSlash}?${query}`;
}

export async function apiClient<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  // Phase 18-07 D-07: attach Supabase JWT to every request so admin
  // routes guarded by require_admin_aal2 receive a valid Bearer token.
  const { data: { session } } = await supabase.auth.getSession();
  const authHeader: Record<string, string> = session?.access_token
    ? { Authorization: `Bearer ${session.access_token}` }
    : {};

  const response = await fetch(`${API_BASE}${normalizePath(path)}`, {
    ...options,
    credentials: "include", // legacy: kept for any remaining cookie-based flow
    headers: {
      "Content-Type": "application/json",
      ...authHeader,
      ...options.headers,
    },
  });

  if (!response.ok) {
    const body = await response
      .json()
      .catch(() => ({ detail: "Unknown error" }));
    throw new ApiError(
      response.status,
      body.detail || body.message || "Request failed",
    );
  }

  if (response.status === 204) return undefined as T;
  return response.json();
}
