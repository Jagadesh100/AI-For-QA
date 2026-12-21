import { useDraggable } from '@dnd-kit/core'
import { daysLabel } from '../constants.js'

export function CardBody({ job, status, onEdit, onDelete, dragging }) {
  return (
    <div
      className={`group rounded-lg border border-l-4 ${status.border} border-slate-200 bg-white p-3 shadow-sm transition-shadow hover:shadow-md dark:border-slate-700 dark:bg-slate-800 ${
        dragging ? 'shadow-xl ring-2 ring-blue-400/50' : ''
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100" title={job.company}>
            {job.company}
          </div>
          <div className="truncate text-sm text-slate-600 dark:text-slate-300" title={job.title}>
            {job.title}
          </div>
        </div>
        {job.url && (
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            onPointerDown={(e) => e.stopPropagation()}
            title="Open LinkedIn job"
            aria-label={`Open LinkedIn job for ${job.company}`}
            className="shrink-0 rounded p-1 text-[#0a66c2] hover:bg-blue-50 dark:text-sky-400 dark:hover:bg-slate-700"
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="currentColor" aria-hidden="true">
              <path d="M20.45 20.45h-3.56v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z" />
            </svg>
          </a>
        )}
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-1.5">
        {job.resume && (
          <span className="max-w-full truncate rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600 dark:bg-slate-700 dark:text-slate-300" title={job.resume}>
            📄 {job.resume}
          </span>
        )}
        {job.salary && (
          <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-xs text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300">
            {job.salary}
          </span>
        )}
      </div>

      <div className="mt-2 flex items-center justify-between">
        <span className="text-xs text-slate-500 dark:text-slate-400">{daysLabel(job.dateApplied)}</span>
        <div className="flex gap-1 opacity-0 transition-opacity focus-within:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100">
          <button
            type="button"
            onPointerDown={(e) => e.stopPropagation()}
            onClick={() => onEdit?.(job)}
            className="rounded px-1.5 py-0.5 text-xs text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-700"
            aria-label={`Edit ${job.company}`}
          >
            Edit
          </button>
          <button
            type="button"
            onPointerDown={(e) => e.stopPropagation()}
            onClick={() => onDelete?.(job)}
            className="rounded px-1.5 py-0.5 text-xs text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-slate-700"
            aria-label={`Delete ${job.company}`}
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  )
}

export default function JobCard({ job, status, onEdit, onDelete }) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({ id: job.id })
  return (
    <div
      ref={setNodeRef}
      {...listeners}
      {...attributes}
      role="group"
      className={`cursor-grab touch-none active:cursor-grabbing ${isDragging ? 'opacity-30' : ''}`}
    >
      <CardBody job={job} status={status} onEdit={onEdit} onDelete={onDelete} />
    </div>
  )
}
