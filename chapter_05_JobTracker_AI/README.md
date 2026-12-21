# Job Tracker AI

Local-first Kanban job tracker. React 18+ · Vite · Tailwind CSS · `idb` (IndexedDB) · `@dnd-kit/core`. No backend; all data stays in your browser.

```bash
npm install
npm run dev      # http://localhost:5173
npm run build
```

- Columns: Wishlist, Applied, Follow-up, Interview, Offer, Rejected (drag cards between them)
- Add (slide-over form), edit, delete (with confirmation), search by company/role
- Light/dark toggle, sort by date (newest/oldest), JSON export, JSON import (merges by `id`)
- Data lives in IndexedDB database `job-tracker`, store `jobs`
