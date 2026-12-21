export const STATUSES = [
  { id: 'wishlist', label: 'Wishlist', border: 'border-l-slate-400', dot: 'bg-slate-400' },
  { id: 'applied', label: 'Applied', border: 'border-l-blue-500', dot: 'bg-blue-500' },
  { id: 'followup', label: 'Follow-up', border: 'border-l-amber-500', dot: 'bg-amber-500' },
  { id: 'interview', label: 'Interview', border: 'border-l-violet-500', dot: 'bg-violet-500' },
  { id: 'offer', label: 'Offer', border: 'border-l-emerald-500', dot: 'bg-emerald-500' },
  { id: 'rejected', label: 'Rejected', border: 'border-l-rose-500', dot: 'bg-rose-500' },
]

export const STATUS_IDS = STATUSES.map((s) => s.id)

export function todayISO() {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

export function daysSince(iso) {
  if (!iso) return 0
  const [y, m, d] = iso.split('-').map(Number)
  const then = new Date(y, m - 1, d)
  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  return Math.max(0, Math.round((today - then) / 86400000))
}

export function daysLabel(iso) {
  const n = daysSince(iso)
  if (n === 0) return 'Today'
  return n === 1 ? '1 day ago' : `${n} days ago`
}

export function newId() {
  return crypto.randomUUID()
}
