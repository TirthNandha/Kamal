import { useState } from 'react'
import type { CommitmentView } from '../api/client'
import { fmtDateTime, minutesLabel, relativeDeadline, tierClasses } from '../lib/format'

const SOURCE_ICON: Record<string, string> = {
  gmail: '✉️',
  calendar: '📅',
  document: '📄',
  voice: '🎤',
  manual: '✍️',
}

export default function CommitmentCard({
  view,
  onNegotiate,
}: {
  view: CommitmentView
  onNegotiate?: (id: string) => void
}) {
  const { commitment: c, plan, risk } = view
  const t = tierClasses(c.risk_tier)
  const score = risk?.score ?? c.current_risk_score
  const [open, setOpen] = useState(false)
  const overdue = c.hard_deadline ? new Date(c.hard_deadline).getTime() < Date.now() : false

  return (
    <div className={`rounded-xl border ${t.border} ${t.bg} p-4`}>
      <div className="flex items-start gap-3">
        <span className={`mt-1 h-2.5 w-2.5 shrink-0 rounded-full ${t.dot}`} />
        <div className="min-w-0 flex-1">
          <div className="flex items-start justify-between gap-3">
            <h4 className="font-medium leading-snug text-slate-100">{c.title}</h4>
            {score != null && (
              <span className={`shrink-0 rounded-md px-2 py-0.5 text-sm font-semibold ${t.text} ${t.bg}`}>
                {Math.round(score)}
              </span>
            )}
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-400">
            <span title={c.source}>{SOURCE_ICON[c.source] ?? '•'} {c.source}</span>
            <span className={overdue ? 'text-risk-red' : ''}>⏰ {relativeDeadline(c.hard_deadline)}</span>
            <span>🛠 {minutesLabel(c.estimated_effort_minutes)}</span>
            {c.stakeholders[0]?.name && <span>👤 {c.stakeholders[0].name}</span>}
          </div>

          {risk?.rationale && <p className="mt-2 text-sm italic text-slate-400">{risk.rationale}</p>}

          {plan && plan.subtasks.length > 0 && (
            <div className="mt-3">
              <button
                onClick={() => setOpen((o) => !o)}
                className="text-xs font-medium text-brand hover:underline"
              >
                {open ? '▾' : '▸'} Plan · {plan.subtasks.length} steps
              </button>
              {open && (
                <ol className="mt-2 space-y-1.5 border-l border-edge pl-3">
                  {plan.subtasks.map((s) => (
                    <li key={s.id} className="text-sm text-slate-300">
                      <span className="text-slate-200">{s.title}</span>
                      <span className="ml-2 text-xs text-slate-500">
                        {minutesLabel(s.effort_minutes)}
                        {s.scheduled_start ? ` · ${fmtDateTime(s.scheduled_start)}` : ''}
                      </span>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          )}

          {onNegotiate && c.risk_tier === 'red' && (
            <button
              onClick={() => onNegotiate(c.id)}
              className="mt-3 rounded-md border border-edge bg-panel-2 px-2.5 py-1 text-xs text-slate-300 hover:border-risk-amber/50 hover:text-risk-amber"
            >
              🕊️ Draft extension request
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
