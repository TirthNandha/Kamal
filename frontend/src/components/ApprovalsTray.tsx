import type { Action } from '../api/client'
import { ACTION_ICON, tierClasses } from '../lib/format'

export default function ApprovalsTray({
  actions,
  onApprove,
  onDecline,
  busyId,
}: {
  actions: Action[]
  onApprove: (id: string) => void
  onDecline: (id: string) => void
  busyId: string | null
}) {
  const pending = actions.filter((a) => a.status === 'proposed')

  return (
    <div className="rounded-2xl border border-edge bg-panel/70 p-4 backdrop-blur">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-300">Approvals</h3>
        <span className="rounded-full bg-panel-2 px-2 py-0.5 text-xs text-slate-400">{pending.length} pending</span>
      </div>

      {pending.length === 0 && (
        <p className="py-6 text-center text-sm text-slate-500">Nothing waiting on you. 🎉</p>
      )}

      <div className="space-y-3">
        {pending.map((a) => {
          const t = tierClasses(a.tier)
          const busy = busyId === a.id
          return (
            <div key={a.id} className={`rounded-xl border ${t.border} bg-panel-2 p-3`}>
              <div className="flex items-center gap-2">
                <span>{ACTION_ICON[a.action_type] ?? '•'}</span>
                <span className="text-sm font-medium text-slate-100">{a.title}</span>
                <span className={`ml-auto rounded px-1.5 py-0.5 text-[10px] uppercase ${t.text} ${t.bg}`}>
                  {a.action_type}
                </span>
              </div>
              {a.summary && <p className="mt-1 text-xs text-slate-400">{a.summary}</p>}
              {a.preview && (
                <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap rounded-md bg-ink/60 p-2 text-xs text-slate-300">
                  {a.preview}
                </pre>
              )}
              <div className="mt-2 flex gap-2">
                <button
                  disabled={busy}
                  onClick={() => onApprove(a.id)}
                  className="rounded-md bg-risk-green/90 px-3 py-1 text-xs font-medium text-ink hover:bg-risk-green disabled:opacity-50"
                >
                  {busy ? '…' : '✓ Approve'}
                </button>
                <button
                  disabled={busy}
                  onClick={() => onDecline(a.id)}
                  className="rounded-md border border-edge px-3 py-1 text-xs text-slate-300 hover:border-risk-red/50 hover:text-risk-red disabled:opacity-50"
                >
                  Decline
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
