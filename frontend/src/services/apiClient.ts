import type { ApiError } from '@/types';

export type ApiMode = 'mock' | 'fastapi';

export interface ApiClientConfig {
  baseUrl: string;
  mode: ApiMode;
  timeoutMs: number;
}

const configuredMode = import.meta.env.VITE_API_MODE;
const resolvedMode: ApiMode = configuredMode === 'fastapi' ? 'fastapi' : 'mock';

export const API_CONFIG: ApiClientConfig = {
  baseUrl: (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1').replace(
    /\/+$/,
    '',
  ),
  mode: resolvedMode,
  timeoutMs: Number(import.meta.env.VITE_API_TIMEOUT_MS ?? 15000),
};

export function isFastApiMode(): boolean {
  return API_CONFIG.mode === 'fastapi';
}

export class ApiHttpError extends Error implements ApiError {
  code: string;
  statusCode: number;
  details?: Record<string, string>;

  constructor(error: ApiError) {
    super(error.message);
    this.name = 'ApiHttpError';
    this.code = error.code;
    this.statusCode = error.statusCode;
    this.details = error.details;
  }
}

let accessToken: string | null = null;
let refreshPromise: Promise<string | null> | null = null;
let unauthorizedHandler: (() => void) | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export async function simulateMockLatency<T>(payload: T, ms = 120): Promise<T> {
  await new Promise((resolve) => setTimeout(resolve, ms));
  return payload;
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  headers?: Record<string, string>;
  timeoutMs?: number;
  skipAuth?: boolean;
  skipRefresh?: boolean;
}

async function parseErrorResponse(response: Response): Promise<ApiHttpError> {
  const statusCode = response.status;
  try {
    const data = (await response.json()) as Partial<ApiError> & { detail?: unknown };
    if (data && typeof data.code === 'string' && typeof data.message === 'string') {
      return new ApiHttpError({
        code: data.code,
        message: data.message,
        statusCode: data.statusCode ?? statusCode,
        details: data.details,
      });
    }
    if (typeof data?.detail === 'string') {
      return new ApiHttpError({
        code: `HTTP_${statusCode}`,
        message: data.detail,
        statusCode,
      });
    }
  } catch {
    // Non-JSON error body
  }

  const fallbackMessages: Record<number, string> = {
    400: 'Invalid request.',
    401: 'Authentication required. Please sign in again.',
    403: 'You do not have permission to perform this action.',
    404: 'Requested resource was not found.',
    409: 'Request conflicts with current resource state.',
    422: 'Validation failed. Please check your input.',
    500: 'Server error occurred. Please try again later.',
  };

  return new ApiHttpError({
    code: `HTTP_${statusCode}`,
    message: fallbackMessages[statusCode] ?? `Request failed with status ${statusCode}.`,
    statusCode,
  });
}

async function rawFetch(
  path: string,
  options: RequestOptions,
  token: string | null,
): Promise<Response> {
  const controller = new AbortController();
  const timeout = options.timeoutMs ?? API_CONFIG.timeoutMs;
  const timer = setTimeout(() => controller.abort(), timeout);

  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...options.headers,
  };

  let body: BodyInit | undefined;
  if (options.body !== undefined) {
    if (options.body instanceof FormData) {
      body = options.body;
    } else {
      headers['Content-Type'] = headers['Content-Type'] ?? 'application/json';
      body = JSON.stringify(options.body);
    }
  }

  if (!options.skipAuth && token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const url = `${API_CONFIG.baseUrl}${path.startsWith('/') ? path : `/${path}`}`;

  try {
    return await fetch(url, {
      method: options.method ?? 'GET',
      headers,
      body,
      credentials: 'include',
      signal: controller.signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiHttpError({
        code: 'REQUEST_TIMEOUT',
        message: `Request timed out after ${timeout}ms.`,
        statusCode: 408,
      });
    }
    throw new ApiHttpError({
      code: 'NETWORK_ERROR',
      message: 'Unable to reach the RuralFreight API server.',
      statusCode: 0,
    });
  } finally {
    clearTimeout(timer);
  }
}

export async function refreshAccessToken(): Promise<string | null> {
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    try {
      const response = await rawFetch(
        '/auth/refresh',
        { method: 'POST', skipAuth: true, skipRefresh: true },
        null,
      );
      if (!response.ok) {
        setAccessToken(null);
        unauthorizedHandler?.();
        return null;
      }
      const data = (await response.json()) as { accessToken?: string };
      if (!data.accessToken) {
        setAccessToken(null);
        unauthorizedHandler?.();
        return null;
      }
      setAccessToken(data.accessToken);
      return data.accessToken;
    } catch {
      setAccessToken(null);
      unauthorizedHandler?.();
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  if (!isFastApiMode()) {
    throw new ApiHttpError({
      code: 'MOCK_MODE_ACTIVE',
      message: 'HTTP apiRequest called while VITE_API_MODE is set to mock.',
      statusCode: 0,
    });
  }

  let response = await rawFetch(path, options, accessToken);

  if (response.status === 401 && !options.skipAuth && !options.skipRefresh) {
    const newToken = await refreshAccessToken();
    if (newToken) {
      response = await rawFetch(path, options, newToken);
    } else {
      throw new ApiHttpError({
        code: 'SESSION_EXPIRED',
        message: 'Your session has expired. Please sign in again.',
        statusCode: 401,
      });
    }
  }

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get('content-type') ?? '';
  if (contentType.includes('application/json')) {
    return (await response.json()) as T;
  }
  return (await response.text()) as unknown as T;
}
