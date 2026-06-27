import type { CommitmentView } from '../api/client'
import { TIER_HEX, hoursUntil } from '../lib/format'

// The signature visual: every commitment plotted by time-to-deadline (x) and
// miss-probability (y), over tier bands. Urgent + risky items pull to the
// top-left "danger" corner.

const W = 820
const H = 360
const PAD = { l: 44, r: 20, t: 18, b: 34 }
const MAX_HOURS = 168 // 7 days

function xFor(hours: number): number {
  const clamped = Math.max(0, Math.min(MAX_HOURS, hours))
  const inner = W - PAD.l - PAD.r
  return PAD.l + (clamped / MAX_HOURS) * inner
}

function yFor(score: number): number {
  const inner = H - PAD.t - PAD.b
  return PAD.t + (1 - score / 100) * inner // 100 at top
}

function band(scoreHi: number, scoreLo: number): { y: number; h: number } {
  const yHi = yFor(scoreHi)
  const yLo = yFor(scoreLo)
  return { y: yHi, h: yLo - yHi }
}

export default function RiskRadar({ items }: { items: CommitmentView[] }) {
  const plotted = items.filter((it) => it.risk || it.commitment.current_risk_score != null)

  const red = band(100, 70)
  const amber = band(70, 40)
  const green = band(40, 0)

  return (
    <div className="rounded-2xl border border-edge bg-panel/70 p-4 backdrop-blur">
      <div className="mb-1 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-300">Risk Radar</h3>
        <span className="text-xs text-slate-500">deadline × miss-probability</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Risk radar">
        {/* tier bands */}
        <rect x={PAD.l} y={red.y} width={W - PAD.l - PAD.r} height={red.h} fill={TIER_HEX.red} opacity={0.07} />
        <rect x={PAD.l} y={amber.y} width={W - PAD.l - PAD.r} height={amber.h} fill={TIER_HEX.amber} opacity={0.06} />
        <rect x={PAD.l} y={green.y} width={W - PAD.l - PAD.r} height={green.h} fill={TIER_HEX.green} opacity={0.06} />

        {/* axes */}
        <line x1={PAD.l} y1={H - PAD.b} x2={W - PAD.r} y2={H - PAD.b} stroke="#243152" />
        <line x1={PAD.l} y1={PAD.t} x2={PAD.l} y2={H - PAD.b} stroke="#243152" />

        {/* y ticks */}
        {[0, 40, 70, 100].map((s) => (
          <g key={s}>
            <text x={PAD.l - 8} y={yFor(s) + 4} textAnchor="end" fontSize="11" fill="#64748b">
              {s}
            </text>
            <line x1={PAD.l} y1={yFor(s)} x2={W - PAD.r} y2={yFor(s)} stroke="#1b2540" strokeDasharray="3 4" />
          </g>
        ))}

        {/* x ticks */}
        {[
          [0, 'now'],
          [24, '1d'],
          [72, '3d'],
          [168, '7d'],
        ].map(([hrs, label]) => (
          <text key={label as string} x={xFor(hrs as number)} y={H - PAD.b + 18} textAnchor="middle" fontSize="11" fill="#64748b">
            {label as string}
          </text>
        ))}

        {/* danger corner label */}
        <text x={PAD.l + 6} y={PAD.t + 14} fontSize="11" fill={TIER_HEX.red} opacity={0.8}>
          ▲ danger
        </text>

        {/* points */}
        {plotted.map((it) => {
          const score = it.risk?.score ?? it.commitment.current_risk_score ?? 0
          const tier = (it.risk?.tier ?? it.commitment.risk_tier ?? 'green') as keyof typeof TIER_HEX
          const h = hoursUntil(it.commitment.hard_deadline) ?? MAX_HOURS
          const cx = xFor(h)
          const cy = yFor(score)
          const r = Math.max(6, Math.min(16, Math.sqrt(it.commitment.estimated_effort_minutes) * 0.7))
          return (
            <g key={it.commitment.id} className="transition-all duration-700">
              {tier === 'red' && (
                <circle cx={cx} cy={cy} r={r} fill="none" stroke={TIER_HEX.red} strokeWidth={2}>
                  <animate attributeName="r" values={`${r};${r + 14}`} dur="1.6s" repeatCount="indefinite" />
                  <animate attributeName="opacity" values="0.55;0" dur="1.6s" repeatCount="indefinite" />
                </circle>
              )}
              <circle cx={cx} cy={cy} r={r} fill={TIER_HEX[tier]} opacity={0.9} stroke="#0b1220" strokeWidth={1.5}>
                <title>
                  {it.commitment.title} — {Math.round(score)}/100 ({tier})
                </title>
              </circle>
            </g>
          )
        })}

        {plotted.length === 0 && (
          <text x={W / 2} y={H / 2} textAnchor="middle" fontSize="13" fill="#475569">
            No commitments yet — run Kamal or add one below.
          </text>
        )}
      </svg>
    </div>
  )
}
