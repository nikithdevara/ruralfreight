/**
 * HTTP client boundary for future FastAPI integration.
 * All service modules will route network requests through this module
 * once the Python FastAPI + PostgreSQL/PostGIS backend is connected.
 */

export interface ApiClientConfig {
  baseUrl: string;
  mode: 'mock' | 'fastapi';
}

export const API_CONFIG: ApiClientConfig = {
  baseUrl: import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1',
  mode: 'mock',
};

export async function simulateMockLatency<T>(payload: T, ms = 120): Promise<T> {
  await new Promise((resolve) => setTimeout(resolve, ms));
  return payload;
}
