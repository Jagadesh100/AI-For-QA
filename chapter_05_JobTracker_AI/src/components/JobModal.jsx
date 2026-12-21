import { useEffect, useState } from 'react'
import { STATUSES, todayISO } from '../constants.js'

const inputCls =
  'w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-100'

function validUrl(v) {
  try {
    const u = new URL(v)
    return u.protocol === 'http:' || u.protocol === 'https:'
  } catch {
    return false
  }
}

export default function JobModal({ job, defaultStatus, resumes, onSave, onClose }) {
  const editing = Boolean(job)
  const [form, setForm] = useState(() => ({
    company: job?.company ?? '',
    title: job?.title ?? '',
    url: job?.url ?? '',
    resume: job?.resume ?? '',
    dateApplied: job?.dateApplied ?? todayISO(),
    salary: job?.salary ?? '',
    notes: job?.notes ?? '',
    status: job?.status ?? defaultStatus ?? 'wishlist',
  }))
  const [errors, setErrors] = useState({})

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  function submit(e) {
    e.preventDefault()
    const errs = {}
    if (!form.company.trim()) errs.company = 'Company name is required'
    if (!form.title.trim()) errs.title = 'Job title is required'
    if (form.url.trim() && !validUrl(form.url.trim())) errs.url = 'Enter a valid URL (https://…)'
    if (!form.dateApplied) errs.dateApplied = 'Date is required'
    setErrors(errs)
    if (Object.keys(errs).length) return
    onSave({
      ...form,
      company: form.company.trim(),
      title: form.title.trim(),
      url: form.url.trim(),
      resume: form.resume.trim(),
      salary: form.salary.trim(),
      notes: form.notes.trim(),
    })
  }

  const err = (k) => errors[k] && <p className="mt-1 text-xs text-rose-600 dark:text-rose-400">{errors[k]}</p>
  const label = 'mb-1 block text-xs font-medium text-slate-600 dark:text-slate-300'

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-slate-900/40" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <form
        onSubmit={submit}
        noValidate
        role="dialog"
        aria-modal="true"
        aria-label={editing ? 'Edit job' : 'Add job'}
        className="flex h-full w-full max-w-md flex-col bg-white shadow-2xl dark:bg-slate-900"
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">{editing ? 'Edit job' : 'Add job'}</h2>
          <button type="button" onClick={onClose} aria-label="Close" className="rounded p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800">
            ✕
          </button>
        </div>

        <div className="thin-scroll flex-1 space-y-4 overflow-y-auto px-5 py-4">
          <div>
            <label className={label} htmlFor="f-company">Company *</label>
            <input id="f-company" autoFocus className={inputCls} value={form.company} onChange={set('company')} placeholder="Acme Corp" />
            {err('company')}
          </div>
          <div>
            <label className={label} htmlFor="f-title">Job title / role *</label>
            <input id="f-title" className={inputCls} value={form.title} onChange={set('title')} placeholder="Senior QA Engineer" />
            {err('title')}
          </div>
          <div>
            <label className={label} htmlFor="f-url">LinkedIn job URL</label>
            <input id="f-url" className={inputCls} value={form.url} onChange={set('url')} placeholder="https://www.linkedin.com/jobs/view/…" />
            {err('url')}
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className={label} htmlFor="f-status">Status</label>
              <select id="f-status" className={inputCls} value={form.status} onChange={set('status')}>
                {STATUSES.map((s) => (
                  <option key={s.id} value={s.id}>{s.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className={label} htmlFor="f-date">Date applied</label>
              <input id="f-date" type="date" className={inputCls} value={form.dateApplied} onChange={set('dateApplied')} />
              {err('dateApplied')}
            </div>
          </div>
          <div>
            <label className={label} htmlFor="f-resume">Resume used</label>
            <input id="f-resume" list="resume-options" className={inputCls} value={form.resume} onChange={set('resume')} placeholder="SDE_Resume_v3" />
            <datalist id="resume-options">
              {resumes.map((r) => (
                <option key={r} value={r} />
              ))}
            </datalist>
          </div>
          <div>
            <label className={label} htmlFor="f-salary">Salary range</label>
            <input id="f-salary" className={inputCls} value={form.salary} onChange={set('salary')} placeholder="₹25-30 LPA or $150-180K" />
          </div>
          <div>
            <label className={label} htmlFor="f-notes">Notes</label>
            <textarea id="f-notes" rows={4} className={inputCls} value={form.notes} onChange={set('notes')} placeholder="Recruiter name, referral info…" />
          </div>
        </div>

        <div className="flex justify-end gap-2 border-t border-slate-200 px-5 py-3 dark:border-slate-800">
          <button type="button" onClick={onClose} className="rounded-md px-3 py-2 text-sm text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800">
            Cancel
          </button>
          <button type="submit" className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700">
            {editing ? 'Save changes' : 'Add job'}
          </button>
        </div>
      </form>
    </div>
  )
}
