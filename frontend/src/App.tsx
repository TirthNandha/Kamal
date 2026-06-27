import { useEffect, useState } from 'react'
import { api, type AuthState, type Meta } from './api/client'

type Status = 'loading' | 'ok' | 'error'

function StatusPill({ label, on }: { label: string; on: boolean }) {
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-sm ${
        on
          ? 'border-risk-green/40 bg-risk-green/10 text-risk-green'
          : 'border-edge bg-panel-2 text-slate-400'
      }`}
    >
      <span className={`h-2 w-2 rounded-full ${on ? 'bg-risk-green' : 'bg-slate-500'}`} />
      {label}
    </span>
  )
}

const PHASES = [
  ['0', 'Scaffold'],
  ['1', 'Google plumbing'],
  ['2', 'Watcher + Planner'],
  ['3', 'Risk + Executor'],
  ['4', 'Cockpit UI'],
  ['5', 'Demo polish'],
  ['6', 'Cloud Run'],
]

export default function App() {
  const [status, setStatus] = useState<Status>('loading')
  const [meta, setMeta] = useState<Meta | null>(null)
  const [auth, setAuth] = useState<AuthState | null>(null)

  useEffect(() => {
    api
      .meta()
      .then((m) => {
        setMeta(m)
        setStatus('ok')
      })
      .catch(() => setStatus('error'))
    api.me().then(setAuth).catch(() => setAuth(null))
  }, [])

  return (
    <div className="mx-auto flex min-h-full max-w-5xl flex-col px-6 py-10">
      {/* Header */}
      <header className="flex items-center gap-3">
        <img src="/kamal.svg" alt="Kamal" className="h-10 w-10" />
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Kamal</h1>
          <p className="text-xs text-slate-400">autonomous chief-of-staff</p>
        </div>
        <div className="ml-auto text-xs text-slate-500">
          {meta ? `v${meta.version} · ${meta.env}` : '—'}
        </div>
      </header>

      {/* Hero */}
      <section className="mt-16">
        <p className="text-sm font-medium text-brand">Vibe2Ship · Coding Ninjas × Google for Developers</p>
        <h2 className="mt-3 max-w-3xl text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
          Everyone builds reminders.
          <br />
          <span className="bg-gradient-to-r from-risk-green via-risk-amber to-risk-red bg-clip-text text-transparent">
            Kamal executes.
          </span>
        </h2>
        <p className="mt-5 max-w-2xl text-lg text-slate-300">
          Kamal ingests your real commitments, scores each one&rsquo;s miss-probability, and
          escalates from <span className="text-risk-green">nudge</span> →{' '}
          <span className="text-risk-amber">draft</span> →{' '}
          <span className="text-risk-red">do</span> as a deadline gets dangerous — taking real
          action on your behalf.
        </p>
      </section>

      {/* Live backend status */}
      <section className="mt-12 rounded-2xl border border-edge bg-panel/70 p-6 backdrop-blur">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            System status
          </h3>
          {status === 'loading' && <span className="text-sm text-slate-400">checking…</span>}
          {status === 'error' && <span className="text-sm text-risk-red">backend unreachable</span>}
          {status === 'ok' && <span className="text-sm text-risk-green">backend online</span>}
        </div>
        <div className="mt-4 flex flex-wrap gap-3">
          <StatusPill label="Backend" on={status === 'ok'} />
          <StatusPill label="Gemini" on={!!meta?.gemini_configured} />
          <StatusPill label="Google OAuth" on={!!meta?.oauth_configured} />
          <StatusPill label="Demo mode" on={!!meta?.demo_mode} />
          <StatusPill label={`Store: ${meta?.store_backend ?? '—'}`} on={!!meta} />
        </div>

        {/* Google account connection (Phase 1 plumbing) */}
        <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-edge pt-4">
          {auth?.google_connected ? (
            <span className="text-sm text-risk-green">
              ✓ Connected as {auth.user?.email}
            </span>
          ) : meta?.oauth_configured ? (
            <a
              href={api.loginUrl()}
              className="inline-flex items-center gap-2 rounded-lg bg-brand px-4 py-2 text-sm font-medium text-ink transition hover:opacity-90"
            >
              Connect Google account
            </a>
          ) : (
            <span className="text-sm text-slate-400">
              Connect Google appears here once OAuth credentials are set (Phase 1 / Phase 6).
            </span>
          )}
        </div>
      </section>

      {/* Phase roadmap */}
      <section className="mt-8">
        <div className="flex flex-wrap gap-2">
          {PHASES.map(([n, label], i) => (
            <div
              key={n}
              className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-sm ${
                i === 0
                  ? 'border-brand/40 bg-brand/10 text-brand'
                  : 'border-edge bg-panel-2 text-slate-400'
              }`}
            >
              <span className="font-mono text-xs opacity-70">P{n}</span>
              {label}
            </div>
          ))}
        </div>
      </section>

      <footer className="mt-auto pt-12 text-xs text-slate-500">
        Built with Google Gemini · FastAPI · React. The shipped product&rsquo;s intelligence is
        Google Gemini.
      </footer>
    </div>
  )
}
