import type { RiskTier } from '../api/client'

export const TIER_HEX: Record<RiskTier, string> = {
  green: '#10b981',
  amber: '#f59e0b',
  red: '#ef4444',
}

export function tierClasses(tier: RiskTier | null | undefined): {
  text: string
  bg: string
  border: string
  dot: string
} {
  switch (tier) {
    case 'red':
      return { text: 'text-risk-red', bg: 'bg-risk-red/10', border: 'border-risk-red/40', dot: 'bg-risk-red' }
    case 'amber':
      return { text: 'text-risk-amber', bg: 'bg-risk-amber/10', border: 'border-risk-amber/40', dot: 'bg-risk-amber' }
    case 'green':
      return { text: 'text-risk-green', bg: 'bg-risk-green/10', border: 'border-risk-green/40', dot: 'bg-risk-green' }
    default:
      return { text: 'text-slate-400', bg: 'bg-panel-2', border: 'border-edge', dot: 'bg-slate-500' }
  }
}

export function hoursUntil(iso: string | null): number | null {
  if (!iso) return null
  return (new Date(iso).getTime() - Date.now()) / 3_600_000
}

/** Human relative deadline, e.g. "in 3h", "tomorrow 18:00", "overdue 2h". */
export function relativeDeadline(iso: string | null): string {
  if (!iso) return 'no deadline'
  const h = hoursUntil(iso)!
  if (h < 0) {
    const a = Math.abs(h)
    return a < 24 ? `overdue ${Math.round(a)}h` : `overdue ${Math.round(a / 24)}d`
  }
  if (h < 1) return `in ${Math.round(h * 60)}m`
  if (h < 24) return `in ${Math.round(h)}h`
  const d = Math.round(h / 24)
  return d === 1 ? 'tomorrow' : `in ${d} days`
}

export function fmtDateTime(iso: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function fmtClock(iso: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
}

export function minutesLabel(m: number): string {
  if (m < 60) return `${m}m`
  const h = Math.floor(m / 60)
  const rem = m % 60
  return rem ? `${h}h ${rem}m` : `${h}h`
}

export const ACTION_ICON: Record<string, string> = {
  nudge: '👋',
  draft: '✍️',
  do: '⚡',
  reschedule: '🔁',
  extension: '🕊️',
}
