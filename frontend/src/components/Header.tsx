import type { AuthState, Meta } from '../api/client'
import { api } from '../api/client'

export default function Header({
  meta,
  auth,
  onRun,
  onSeed,
  onReset,
  running,
}: {
  meta: Meta | null
  auth: AuthState | null
  onRun: () => void
  onSeed: () => void
  onReset: () => void
  running: boolean
}) {
  return (
    <header className="flex flex-wrap items-center gap-3">
      <img src="/kamal.svg" alt="Kamal" className="h-9 w-9" />
      <div>
        <h1 className="text-lg font-semibold leading-none tracking-tight">Kamal</h1>
        <p className="text-xs text-slate-400">autonomous chief-of-staff</p>
      </div>

      <div className="ml-auto flex flex-wrap items-center gap-2">
        {auth?.google_connected ? (
          <span className="rounded-full border border-risk-green/40 bg-risk-green/10 px-3 py-1 text-xs text-risk-green">
            ✓ {auth.user?.email}
          </span>
        ) : meta?.oauth_configured ? (
          <a
            href={api.loginUrl()}
            className="rounded-full border border-edge bg-panel-2 px-3 py-1 text-xs text-slate-300 hover:border-brand/50"
          >
            Connect Google
          </a>
        ) : (
          <span className="rounded-full border border-edge bg-panel-2 px-3 py-1 text-xs text-slate-500" title="Set OAuth credentials to enable">
            demo mode
          </span>
        )}

        <button
          onClick={onSeed}
          disabled={running}
          className="rounded-lg border border-edge px-3 py-1.5 text-xs text-slate-300 hover:bg-panel-2 disabled:opacity-50"
          title="Load the seeded killer-demo scenario"
        >
          Seed demo
        </button>
        <button
          onClick={onReset}
          disabled={running}
          className="rounded-lg border border-edge px-3 py-1.5 text-xs text-slate-400 hover:bg-panel-2 disabled:opacity-50"
        >
          Reset
        </button>
        <button
          onClick={onRun}
          disabled={running}
          className="rounded-lg bg-gradient-to-r from-risk-green via-risk-amber to-risk-red px-4 py-1.5 text-sm font-semibold text-ink shadow-lg shadow-risk-amber/10 hover:opacity-95 disabled:opacity-60"
        >
          {running ? '⏳ Agents working…' : '▶ Run Kamal'}
        </button>
      </div>
    </header>
  )
}
