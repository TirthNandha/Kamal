// Thin API client. All calls are same-origin /api/* (Vite proxies to the backend
// in dev; the single container serves both in prod).

const BASE = '/api'

export type RiskTier = 'green' | 'amber' | 'red'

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

export interface Stakeholder {
  name: string
  email: string
  importance: number
}

export interface Subtask {
  id: string
  title: string
  effort_minutes: number
  dependencies: string[]
  scheduled_start: string | null
  scheduled_end: string | null
  done: boolean
}

export interface Commitment {
  id: string
  title: string
  description: string
  source: string
  source_ref: string
  hard_deadline: string | null
  soft_deadline: string | null
  estimated_effort_minutes: number
  stakeholders: Stakeholder[]
  status: string
  current_risk_score: number | null
  risk_tier: RiskTier | null
}

export interface RiskScore {
  id: string
  commitment_id: string
  score: number
  tier: RiskTier
  factors: Record<string, unknown>
  rationale: string
  computed_at: string
}

export interface Plan {
  id: string
  commitment_id: string
  subtasks: Subtask[]
  version: number
}

export interface CommitmentView {
  commitment: Commitment
  plan: Plan | null
  risk: RiskScore | null
  risk_history: RiskScore[]
}

export interface Action {
  id: string
  commitment_id: string | null
  agent: string
  action_type: 'nudge' | 'draft' | 'do' | 'reschedule' | 'extension'
  tier: RiskTier | null
  title: string
  summary: string
  preview: string
  payload: Record<string, any>
  status: 'proposed' | 'approved' | 'executed' | 'declined' | 'failed'
  result: Record<string, unknown> | null
  created_at: string
  decided_at: string | null
}

export interface RunSummary {
  ingested?: number
  processed: number
  by_tier: Record<string, number>
  results: {
    commitment_id: string
    title: string
    risk_score: number
    risk_tier: RiskTier
    actions: { type: string; title: string; status: string }[]
  }[]
  user_id?: string
}

async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { credentials: 'include' })
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`)
  return res.json() as Promise<T>
}

async function postJSON<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!res.ok) throw new Error(`${path} failed: ${res.status}`)
  return res.json() as Promise<T>
}

export const api = {
  // meta + auth
  meta: () => getJSON<Meta>('/meta'),
  me: () => getJSON<AuthState>('/auth/me'),
  loginUrl: () => '/api/auth/login',
  logout: () => postJSON('/auth/logout'),

  // commitments
  commitments: () => getJSON<{ commitments: CommitmentView[] }>('/commitments'),
  commitment: (id: string) => getJSON<CommitmentView>(`/commitments/${id}`),
  negotiate: (id: string) => postJSON<Action>(`/commitments/${id}/negotiate`),

  // capture
  captureText: (text: string) => postJSON<{ commitments: CommitmentView[] }>('/capture/text', { text }),
  captureVoice: (text: string) => postJSON<{ commitments: CommitmentView[] }>('/capture/voice', { text }),
  captureDocument: async (file: File): Promise<{ commitments: CommitmentView[] }> => {
    const fd = new FormData()
    fd.append('file', file)
    const res = await fetch(`${BASE}/capture/document`, { method: 'POST', credentials: 'include', body: fd })
    if (!res.ok) throw new Error(`document capture failed: ${res.status}`)
    return res.json()
  },

  // agents / orchestrator
  run: () => postJSON<RunSummary>('/agents/run'),
  cycle: () => postJSON<RunSummary>('/agents/cycle'),
  ask: (message: string) =>
    postJSON<{ answer: string; tool_calls: { tool: string; args: Record<string, unknown> }[]; steps: number }>(
      '/agents/ask',
      { message },
    ),

  // actions / approvals
  actions: () => getJSON<{ actions: Action[] }>('/actions'),
  pendingActions: () => getJSON<{ actions: Action[] }>('/actions/pending'),
  approve: (id: string) => postJSON<Action>(`/actions/${id}/approve`),
  decline: (id: string) => postJSON<Action>(`/actions/${id}/decline`),

  // demo
  seed: () => postJSON<RunSummary>('/demo/seed'),
  reset: () => postJSON<{ ok: boolean }>('/demo/reset'),
}
