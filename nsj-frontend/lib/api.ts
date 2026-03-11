import { API_BASE_URL, API_ENDPOINTS } from "./constants";
import { log } from "@/lib/logger";

const CSRF_SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS", "TRACE"]);

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export interface ApiFetchOptions extends RequestInit {
  skipRefresh?: boolean;
}

export const ACCESS_TOKEN_STORAGE_KEY = "accessToken";

let accessToken: string | null = null;
let isRefreshing = false;
let refreshPromise: Promise<void> | null = null;
let csrfInitPromise: Promise<void> | null = null;

if (typeof window !== "undefined") {
  const stored = window.localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
  if (stored) accessToken = stored;
}

export function setAuthToken(token: string | null) {
  accessToken = token ?? null;
  if (typeof window !== "undefined") {
    if (token) {
      window.localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
    }
  }
}

export function getAuthToken(): string | null {
  if (!accessToken && typeof window !== "undefined") {
    const stored = window.localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY);
    if (stored) accessToken = stored;
  }
  return accessToken;
}

export function clearAuthToken() {
  accessToken = null;
  if (typeof window !== "undefined") {
    window.localStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
  }
}

function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const match = document.cookie.match(
    new RegExp(`(?:^|;\\s*)${name}=([^;]+)`, "i")
  );
  return match ? decodeURIComponent(match[1]) : undefined;
}

function getCsrfToken(): string | undefined {
  return readCookie("csrftoken");
}

async function ensureCsrfToken(method: string) {
  if (CSRF_SAFE_METHODS.has(method)) return;
  if (typeof document === "undefined") return;
  if (getCsrfToken()) return;

  if (!csrfInitPromise) {
    csrfInitPromise = (async () => {
      try {
        await fetch(`${API_BASE_URL}${API_ENDPOINTS.AUTH.CSRF}`, {
          method: "GET",
          credentials: "include",
          headers: {
            Accept: "application/json, text/plain, */*",
          },
        });
      } catch (error) {
        log.warn("Failed to initialize CSRF token", error);
      } finally {
        csrfInitPromise = null;
      }
    })();
  }

  await csrfInitPromise;
}

async function refreshAccessToken(): Promise<void> {
  if (isRefreshing && refreshPromise) return refreshPromise;

  isRefreshing = true;
  refreshPromise = (async () => {
    try {
      const response = await fetch(
        `${API_BASE_URL}${API_ENDPOINTS.AUTH.REFRESH}`,
        {
          method: "POST",
          credentials: "include",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
        }
      );

      if (!response.ok) {
        clearAuthToken();
        throw new Error("Failed to refresh token");
      }

      const data = await response.json().catch(() => null);
      const newToken =
        data?.access_token || data?.accessToken || data?.token || null;
      if (newToken) {
        setAuthToken(newToken);
      } else {
        clearAuthToken();
      }
    } finally {
      isRefreshing = false;
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

function buildHeaders(
  userHeaders: HeadersInit | undefined,
  isFormDataBody: boolean,
  shouldSetContentType: boolean,
  method: string,
  csrfToken: string | undefined
): HeadersInit {
  const authToken = getAuthToken();
  const base: Record<string, string> = {
    Accept: "application/json",
  };

  // Only set Content-Type when there's a non-FormData body to send.
  // This avoids sending the Content-Type header for methods without a body
  // (e.g. DELETE without body) which can trigger unnecessary CORS preflights.
  if (shouldSetContentType && !isFormDataBody) {
    base["Content-Type"] = "application/json";
  }

  if (authToken) {
    base.Authorization = `Bearer ${authToken}`;
  }

  if (!CSRF_SAFE_METHODS.has(method) && csrfToken) {
    base["X-CSRFToken"] = csrfToken;
  }

  return {
    ...base,
    ...(userHeaders || {}),
  };
}

async function handleResponse<T>(response: Response, url: string): Promise<T> {
  if (!response.ok) {
    const data = (await response.json().catch(() => ({}))) as Record<
      string,
      unknown
    >;
    const message =
      (typeof data.detail === "string" && data.detail) ||
      (typeof data.message === "string" && data.message) ||
      "An error occurred";
    const code = typeof data.code === "string" ? data.code : "UNKNOWN_ERROR";
    log.error(`API error: ${url} [${response.status}] ${message}`, data);
    throw new ApiError(response.status, code, message);
  }

  const contentType = response.headers.get("content-type");
  if (contentType?.includes("application/json")) {
    return (await response.json()) as T;
  }
  return {} as T;
}

export async function apiFetch<T>(
  path: string,
  options: ApiFetchOptions = {}
): Promise<T> {
  const { skipRefresh = false, headers: userHeaders, body, ...rest } = options;
  const method = (rest.method || "GET").toUpperCase();
  const url = `${API_BASE_URL}${path}`;

  const rawBody =
    body && Object.prototype.toString.call(body) === "[object Object]"
      ? JSON.stringify(body)
      : body;

  const isFormDataBody =
    typeof FormData !== "undefined" && rawBody instanceof FormData;

  await ensureCsrfToken(method);

  const csrfToken = getCsrfToken();

  const shouldSetContentType = rawBody !== undefined && rawBody !== null;
  const headers = buildHeaders(
    userHeaders,
    isFormDataBody,
    shouldSetContentType,
    method,
    csrfToken
  );

  const config: RequestInit = {
    ...rest,
    method,
    credentials: "include",
    headers,
    body: rawBody,
  };

  try {
    const response = await fetch(url, config);

    if (response.status === 401 && !skipRefresh) {
      await refreshAccessToken();
      const refreshedCsrfToken = getCsrfToken();
      const retryHeaders = buildHeaders(
        userHeaders,
        isFormDataBody,
        shouldSetContentType,
        method,
        refreshedCsrfToken
      );
      const retryResponse = await fetch(url, {
        ...config,
        headers: retryHeaders,
      });
      return handleResponse<T>(retryResponse, url);
    }

    return handleResponse<T>(response, url);
  } catch (error) {
    log.error(`Network/API error: ${url}`, error);
    if (error instanceof ApiError) throw error;
    throw new ApiError(0, "NETWORK_ERROR", "Network error occurred");
  }
}

export const api = {
  get: <T>(path: string, options?: ApiFetchOptions) =>
    apiFetch<T>(path, { ...options, method: "GET" }),
  post: <T>(path: string, body?: unknown, options?: ApiFetchOptions) =>
    apiFetch<T>(path, { ...options, method: "POST", body: body as BodyInit }),
  put: <T>(path: string, body?: unknown, options?: ApiFetchOptions) =>
    apiFetch<T>(path, { ...options, method: "PUT", body: body as BodyInit }),
  patch: <T>(path: string, body?: unknown, options?: ApiFetchOptions) =>
    apiFetch<T>(path, { ...options, method: "PATCH", body: body as BodyInit }),
  delete: <T>(path: string, options?: ApiFetchOptions) =>
    apiFetch<T>(path, { ...options, method: "DELETE" }),
};
