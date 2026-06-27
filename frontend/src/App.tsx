import { useCallback, useEffect, useState } from 'react'
import { api, type Action, type AuthState, type CommitmentView, type Meta } from './api/client'
import ActivityFeed from './components/ActivityFeed'
import ApprovalsTray from './components/ApprovalsTray'
import CaptureBar from './components/CaptureBar'
import CommitmentCard from './components/CommitmentCard'
import Header from './components/Header'
import RiskRadar from './components/RiskRadar'

function TierStat({ label, count, cls }: { label: string; count: number; cls: string }) {
  return (
    <div className="flex-1 rounded-xl border border-edge bg-panel/70 p-3 text-center backdrop-blur">
      <div className={`text-2xl font-bold ${cls}`}>{count}</div>
      <div className="text-xs uppercase tracking-wider text-slate-500">{label}</div>
    </div>
  )
}

export default function App() {
  const [meta, setMeta] = useState<Meta | null>(null)
  const [auth, setAuth] = useState<AuthState | null>(null)
  const [items, setItems] = useState<CommitmentView[]>([])
  const [actions, setActions] = useState<Action[]>([])
  const [running, setRunning] = useState(false)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [note, setNote] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    const [c, a] = await Promise.all([api.commitments(), api.actions()])
    setItems(c.commitments)
    setActions(a.actions)
  }, [])

  useEffect(() => {
    api.meta().then(setMeta).catch(() => {})
    api.me().then(setAuth).catch(() => {})
    refresh().catch(() => setNote('Could not reach the backend.'))
  }, [refresh])

  const withRunning = async (fn: () => Promise<unknown>, msg?: string) => {
    setRunning(true)
    setNote(msg ?? null)
    try {
      await fn()
      await refresh()
    } catch {
      setNote('Something went wrong — the agents may be rate-limited; try again shortly.')
    } finally {
      setRunning(false)
      setTimeout(() => setNote(null), 4000)
    }
  }

  const runKamal = () => withRunning(() => api.run(), 'Kamal is scanning, planning, scoring, and acting…')
  const seed = () => withRunning(() => api.seed(), 'Loading the demo scenario…')
  const reset = () => withRunning(() => api.reset())
  const captureText = (text: string) => withRunning(() => api.captureText(text), 'Reading your commitment…')
  const captureDoc = (file: File) => withRunning(() => api.captureDocument(file), 'Extracting from document…')
  const negotiate = (id: string) => withRunning(() => api.negotiate(id), 'Drafting an extension request…')

  const act = async (id: string, kind: 'approve' | 'decline') => {
    setBusyId(id)
    try {
      await (kind === 'approve' ? api.approve(id) : api.decline(id))
      await refresh()
    } finally {
      setBusyId(null)
    }
  }

  const counts = { red: 0, amber: 0, green: 0 }
  for (const it of items) {
    const tier = it.commitment.risk_tier
    if (tier && tier in counts) counts[tier as keyof typeof counts]++
  }
  const sorted = [...items].sort(
    (a, b) => (b.commitment.current_risk_score ?? 0) - (a.commitment.current_risk_score ?? 0),
  )
  const pendingCount = actions.filter((a) => a.status === 'proposed').length

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
      <Header meta={meta} auth={auth} onRun={runKamal} onSeed={seed} onReset={reset} running={running} />

      {note && (
        <div className="mt-4 rounded-lg border border-brand/30 bg-brand/10 px-4 py-2 text-sm text-brand">
          {note}
        </div>
      )}

      {/* Tier summary */}
      <div className="mt-5 flex gap-3">
        <TierStat label="Red · danger" count={counts.red} cls="text-risk-red" />
        <TierStat label="Amber · rising" count={counts.amber} cls="text-risk-amber" />
        <TierStat label="Green · on track" count={counts.green} cls="text-risk-green" />
        <TierStat label="Awaiting you" count={pendingCount} cls="text-brand" />
      </div>

      {/* Capture */}
      <div className="mt-5">
        <CaptureBar onText={captureText} onDocument={captureDoc} busy={running} />
      </div>

      {/* Radar */}
      <div className="mt-5">
        <RiskRadar items={items} />
      </div>

      {/* Main grid */}
      <div className="mt-5 grid grid-cols-1 gap-5 lg:grid-cols-5">
        <section className="lg:col-span-3">
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Today · {sorted.length} commitments
          </h3>
          {sorted.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-edge bg-panel/40 p-10 text-center text-sm text-slate-500">
              Nothing tracked yet. Hit <span className="text-brand">Run Kamal</span> or{' '}
              <span className="text-brand">Seed demo</span> to see it work.
            </div>
          ) : (
            <div className="space-y-3">
              {sorted.map((it) => (
                <CommitmentCard key={it.commitment.id} view={it} onNegotiate={negotiate} />
              ))}
            </div>
          )}
        </section>

        <aside className="space-y-5 lg:col-span-2">
          <ApprovalsTray
            actions={actions}
            onApprove={(id) => act(id, 'approve')}
            onDecline={(id) => act(id, 'decline')}
            busyId={busyId}
          />
          <ActivityFeed actions={actions} />
        </aside>
      </div>

      <footer className="mt-10 pb-6 text-center text-xs text-slate-600">
        Built with Google Gemini · FastAPI · React · Cloud Run. The shipped product&rsquo;s intelligence is Google Gemini.
      </footer>
    </div>
  )
}
