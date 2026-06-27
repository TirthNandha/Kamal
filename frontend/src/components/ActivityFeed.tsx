import type { Action } from '../api/client'
import { ACTION_ICON, fmtClock, tierClasses } from '../lib/format'

const STATUS_LABEL: Record<string, string> = {
  executed: 'done',
  proposed: 'staged',
  approved: 'approved',
  declined: 'declined',
  failed: 'failed',
}

export default function ActivityFeed({ actions }: { actions: Action[] }) {
  return (
    <div className="rounded-2xl border border-edge bg-panel/70 p-4 backdrop-blur">
      <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">Agent Activity</h3>
      {actions.length === 0 && <p className="py-4 text-center text-sm text-slate-500">No agent activity yet.</p>}
      <ol className="space-y-2.5">
        {actions.slice(0, 30).map((a) => {
          const t = tierClasses(a.tier)
          return (
            <li key={a.id} className="flex items-start gap-2.5 text-sm">
              <span className="mt-0.5">{ACTION_ICON[a.action_type] ?? '•'}</span>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="truncate text-slate-200">{a.title}</span>
                  <span className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] ${t.text} ${t.bg}`}>
                    {STATUS_LABEL[a.status] ?? a.status}
                  </span>
                </div>
                <div className="text-xs text-slate-500">
                  {a.agent} · {fmtClock(a.created_at)}
                </div>
              </div>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
