// Thin API client. All calls are same-origin /api/* (Vite proxies to the backend
// in dev; the single container serves both in prod).

const BASE = '/api'

export interface Meta {
  app_name: string
  version: string
  env: string
  demo_mode: boolean
  gemini_configured: boolean
  oauth_configured: boolean
  store_backend: string
}

export interface AuthState {
  authenticated: boolean
  user: { id: string; email: string; name: string } | null
  google_connected: boolean
  oauth_configured?: boolean
}

async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { credentials: 'include' })
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`)
  return res.json() as Promise<T>
}

export const api = {
  meta: () => getJSON<Meta>('/meta'),
  health: () => getJSON<{ status: string }>('/health'),
  me: () => getJSON<AuthState>('/auth/me'),
  // Full-page navigation (OAuth redirect can't be an XHR).
  loginUrl: () => '/api/auth/login',
}
