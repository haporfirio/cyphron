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
  const response = await fetch(`${API_BASE}${normalizePath(path)}`, {
    ...options,
    credentials: "include", // CRITICAL: sends httponly cookies
    headers: {
      "Content-Type": "application/json",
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
