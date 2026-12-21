import { useDroppable } from '@dnd-kit/core'
import JobCard from './JobCard.jsx'

export default function Column({ status, jobs, onAdd, onEdit, onDelete }) {
  const { setNodeRef, isOver } = useDroppable({ id: status.id })
  return (
    <section
      ref={setNodeRef}
      className={`flex h-full w-72 shrink-0 flex-col rounded-xl border bg-slate-100/70 transition-colors dark:bg-slate-900/60 ${
        isOver ? 'border-blue-400 bg-blue-50/60 dark:border-blue-500 dark:bg-slate-800/60' : 'border-slate-200 dark:border-slate-800'
      }`}
      aria-label={`${status.label} column`}
    >
      <header className="flex items-center justify-between px-3 py-2.5">
        <div className="flex items-center gap-2">
          <span className={`h-2.5 w-2.5 rounded-full ${status.dot}`} />
          <h2 className="text-sm font-semibold text-slate-800 dark:text-slate-100">{status.label}</h2>
          <span
            data-testid={`count-${status.id}`}
            className="rounded-full bg-slate-200 px-2 text-xs font-medium text-slate-600 dark:bg-slate-700 dark:text-slate-300"
          >
            {jobs.length}
          </span>
        </div>
        <button
          type="button"
          onClick={() => onAdd(status.id)}
          className="rounded p-1 text-slate-500 hover:bg-slate-200 dark:text-slate-400 dark:hover:bg-slate-700"
          aria-label={`Add job to ${status.label}`}
          title={`Add to ${status.label}`}
        >
          <svg viewBox="0 0 20 20" className="h-4 w-4" fill="currentColor" aria-hidden="true">
            <path d="M10 3a1 1 0 0 1 1 1v5h5a1 1 0 1 1 0 2h-5v5a1 1 0 1 1-2 0v-5H4a1 1 0 1 1 0-2h5V4a1 1 0 0 1 1-1z" />
          </svg>
        </button>
      </header>
      <div className="thin-scroll flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto px-2 pb-2">
        {jobs.map((job) => (
          <JobCard key={job.id} job={job} status={status} onEdit={onEdit} onDelete={onDelete} />
        ))}
        {jobs.length === 0 && (
          <div className="rounded-lg border border-dashed border-slate-300 p-4 text-center text-xs text-slate-400 dark:border-slate-700 dark:text-slate-500">
            No jobs
          </div>
        )}
      </div>
    </section>
  )
}
