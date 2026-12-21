import { openDB } from 'idb'

const DB_NAME = 'job-tracker'
const STORE = 'jobs'

let dbPromise

function getDb() {
  if (!dbPromise) {
    dbPromise = openDB(DB_NAME, 1, {
      upgrade(db) {
        const store = db.createObjectStore(STORE, { keyPath: 'id' })
        store.createIndex('status', 'status')
      },
    })
  }
  return dbPromise
}

export async function getAllJobs() {
  return (await getDb()).getAll(STORE)
}

export async function saveJob(job) {
  return (await getDb()).put(STORE, job)
}

export async function deleteJob(id) {
  return (await getDb()).delete(STORE, id)
}

export async function saveJobs(jobs) {
  const db = await getDb()
  const tx = db.transaction(STORE, 'readwrite')
  await Promise.all([...jobs.map((j) => tx.store.put(j)), tx.done])
}
