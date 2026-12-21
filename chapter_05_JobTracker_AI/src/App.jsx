import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { DndContext, DragOverlay, PointerSensor, useSensor, useSensors } from '@dnd-kit/core'
import { deleteJob, getAllJobs, saveJob, saveJobs } from './db.js'
import { STATUSES, STATUS_IDS, newId, todayISO } from './constants.js'
import Column from './components/Column.jsx'
import { CardBody } from './components/JobCard.jsx'
import JobModal from './components/JobModal.jsx'
import ConfirmDialog from './components/ConfirmDialog.jsx'

const btn =
  'rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700'

function normalizeImported(raw) {
  const list = Array.isArray(raw) ? raw : raw?.jobs
  if (!Array.isArray(list)) throw new Error('File does not contain a list of jobs.')
  const out = list
    .filter((j) => j && typeof j === 'object' && String(j.company ?? '').trim() && String(j.title ?? '').trim())
    .map((j) => ({
      id: typeof j.id === 'string' && j.id ? j.id : newId(),
      company: String(j.company).trim(),
      title: String(j.title).trim(),
      url: String(j.url ?? ''),
      resume: String(j.resume ?? ''),
      dateApplied: /^\d{4}-\d{2}-\d{2}$/.test(j.dateApplied ?? '') ? j.dateApplied : todayISO(),
      salary: String(j.salary ?? ''),
      notes: String(j.notes ?? ''),
      status: STATUS_IDS.includes(j.status) ? j.status : 'wishlist',
      createdAt: Number(j.createdAt) || Date.now(),
    }))
  if (!out.length) throw new Error('No valid jobs found in file.')
  return out
}

export default function App() {
  const [jobs, setJobs] = useState([])
  const [loaded, setLoaded] = useState(false)
  const [error, setError] = useState('')
  const [query, setQuery] = useState('')
  const [sortOrder, setSortOrder] = useState(() => localStorage.getItem('jt-sort') || 'newest')
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const [modal, setModal] = useState(null) // { job?, status? }
  const [toDelete, setToDelete] = useState(null)
  const [activeId, setActiveId] = useState(null)
  const fileRef = useRef(null)

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 6 } }))

  useEffect(() => {
    getAllJobs()
      .then(setJobs)
      .catch((e) => setError(`Could not load data: ${e.message}`))
      .finally(() => setLoaded(true))
  }, [])

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('jt-theme', dark ? 'dark' : 'light')
  }, [dark])

  useEffect(() => localStorage.setItem('jt-sort', sortOrder), [sortOrder])

  const persist = useCallback(async (fn) => {
    try {
      await fn()
    } catch (e) {
      setError(`Save failed: ${e.message}`)
    }
  }, [])

  const resumes = useMemo(() => [...new Set(jobs.map((j) => j.resume).filter(Boolean))].sort(), [jobs])

  const grouped = useMemo(() => {
    const q = query.trim().toLowerCase()
    const dir = sortOrder === 'newest' ? -1 : 1
    const map = Object.fromEntries(STATUS_IDS.map((id) => [id, []]))
    for (const j of jobs) {
      if (q && !j.company.toLowerCase().includes(q) && !j.title.toLowerCase().includes(q)) continue
      ;(map[j.status] ?? map.wishlist).push(j)
    }
    for (const id of STATUS_IDS) {
      map[id].sort((a, b) => dir * (a.dateApplied.localeCompare(b.dateApplied) || (a.createdAt ?? 0) - (b.createdAt ?? 0)))
    }
    return map
  }, [jobs, query, sortOrder])

  function handleSave(data) {
    const existing = modal?.job
    const job = existing ? { ...existing, ...data } : { ...data, id: newId(), createdAt: Date.now() }
    setJobs((prev) => (existing ? prev.map((j) => (j.id === job.id ? job : j)) : [...prev, job]))
    setModal(null)
    persist(() => saveJob(job))
  }

  function confirmDelete() {
    const id = toDelete.id
    setJobs((prev) => prev.filter((j) => j.id !== id))
    setToDelete(null)
    persist(() => deleteJob(id))
  }

  function handleDragEnd({ active, over }) {
    setActiveId(null)
    if (!over) return
    const job = jobs.find((j) => j.id === active.id)
    if (!job || job.status === over.id || !STATUS_IDS.includes(over.id)) return
    const updated = { ...job, status: over.id }
    setJobs((prev) => prev.map((j) => (j.id === job.id ? updated : j)))
    persist(() => saveJob(updated))
  }

  function exportJson() {
    const blob = new Blob([JSON.stringify({ exportedAt: new Date().toISOString(), jobs }, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `job-tracker-${todayISO()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  async function importJson(e) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    try {
      const imported = normalizeImported(JSON.parse(await file.text()))
      await saveJobs(imported)
      setJobs(await getAllJobs())
      setError('')
    } catch (err) {
      setError(`Import failed: ${err.message}`)
    }
  }

  const activeJob = jobs.find((j) => j.id === activeId)
  const activeStatus = activeJob && STATUSES.find((s) => s.id === activeJob.status)

  return (
    <div className="flex h-full flex-col bg-white text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <header className="flex flex-wrap items-center gap-3 border-b border-slate-200 px-4 py-3 dark:border-slate-800">
        <h1 className="text-lg font-semibold tracking-tight">Job Tracker</h1>
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search company or role…"
          aria-label="Search jobs"
          className="min-w-48 flex-1 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm placeholder-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30 sm:max-w-sm dark:border-slate-700 dark:bg-slate-900"
        />
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <select value={sortOrder} onChange={(e) => setSortOrder(e.target.value)} aria-label="Sort by date" className={btn}>
            <option value="newest">Newest first</option>
            <option value="oldest">Oldest first</option>
          </select>
          <button className={btn} onClick={exportJson} title="Export all data as JSON">Export</button>
          <button className={btn} onClick={() => fileRef.current?.click()} title="Import JSON (merges by id)">Import</button>
          <input ref={fileRef} type="file" accept="application/json,.json" onChange={importJson} className="hidden" />
          <button className={btn} onClick={() => setDark((d) => !d)} aria-label="Toggle dark mode" title="Toggle light/dark">
            {dark ? '☀️' : '🌙'}
          </button>
          <button
            onClick={() => setModal({ status: 'applied' })}
            className="rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
          >
            + Add job
          </button>
        </div>
      </header>

      {error && (
        <div role="alert" className="flex items-center justify-between bg-rose-50 px-4 py-2 text-sm text-rose-700 dark:bg-rose-950 dark:text-rose-300">
          <span>{error}</span>
          <button onClick={() => setError('')} aria-label="Dismiss error">✕</button>
        </div>
      )}

      <main className="thin-scroll min-h-0 flex-1 overflow-x-auto p-4">
        {!loaded ? (
          <p className="text-sm text-slate-500">Loading…</p>
        ) : (
          <DndContext sensors={sensors} onDragStart={({ active }) => setActiveId(active.id)} onDragEnd={handleDragEnd} onDragCancel={() => setActiveId(null)}>
            <div className="flex h-full gap-3">
              {STATUSES.map((s) => (
                <Column
                  key={s.id}
                  status={s}
                  jobs={grouped[s.id]}
                  onAdd={(status) => setModal({ status })}
                  onEdit={(job) => setModal({ job })}
                  onDelete={setToDelete}
                />
              ))}
            </div>
            <DragOverlay>{activeJob && <CardBody job={activeJob} status={activeStatus} dragging />}</DragOverlay>
          </DndContext>
        )}
      </main>

      {modal && (
        <JobModal job={modal.job} defaultStatus={modal.status} resumes={resumes} onSave={handleSave} onClose={() => setModal(null)} />
      )}
      {toDelete && (
        <ConfirmDialog
          title="Delete job?"
          message={`“${toDelete.title}” at ${toDelete.company} will be permanently removed.`}
          onConfirm={confirmDelete}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  )
}
