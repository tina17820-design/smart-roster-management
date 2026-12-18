import { useCallback, useEffect, useState } from 'react'
import { api, RESOURCES } from './services/api'
import Dashboard from './pages/Dashboard'
import RosterPage from './pages/RosterPage'
import Conflicts from './pages/Conflicts'
import { Team, Brands, TimeOff } from './pages/Manage'

const PAGES = { Dashboard, Roster: RosterPage, Conflicts, Team, Brands, 'Time off': TimeOff }

export default function App() {
  const [page, setPage] = useState('Dashboard')
  const [month, setMonth] = useState('2027-01')
  const [db, setDb] = useState(null)
  const [roster, setRoster] = useState(null)
  const [from, setFrom] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState(null)
  const [year, mm] = month.split('-').map(Number)
  const base = `/rosters/${year}/${mm}`

  const reload = useCallback(async () => {
    try {
      const lists = await Promise.all(RESOURCES.map(r => api.get(`/${r}`)))
      setDb(Object.fromEntries(RESOURCES.map((r, i) => [r, lists[i]])))
      setRoster(await api.get(base).catch(e => { if (e.status === 404) return null; throw e }))
    } catch (e) { setMessage({ error: true, text: e.message }) }
  }, [base])
  useEffect(() => { setFrom(''); reload() }, [reload])

  // Every change goes through here: run it, then refetch so coverage is revalidated.
  const run = async (action, done) => {
    setBusy(true); setMessage(null)
    try {
      const result = await action()
      await reload()
      if (done) setMessage({ text: done })
      return result ?? true
    } catch (e) {
      setMessage({ error: true, text: e.message })
      return false
    } finally { setBusy(false) }
  }

  const generate = () => run(() => api.post('/rosters/generate', { year, month: mm, from_date: from || null }),
    from ? `Replanned from ${from}. Earlier days and manual edits were kept.` : 'Roster generated. Manual edits were kept.')

  if (!db) return <p className="p-8">{message?.text || 'Loading…'}</p>
  const Page = PAGES[page]
  const critical = roster?.conflicts.filter(c => c.severity === 'CRITICAL').length || 0

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white px-4 py-3">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="mr-2 text-lg font-semibold">Smart Roster</h1>
          <nav className="flex flex-wrap gap-1">
            {Object.keys(PAGES).map(p => (
              <button key={p} onClick={() => setPage(p)}
                className={`cursor-pointer rounded-md px-3 py-1.5 text-sm ${page === p ? 'bg-indigo-50 font-semibold text-indigo-700' : 'text-slate-600 hover:bg-slate-100'}`}>
                {p}{p === 'Conflicts' && critical > 0 && <span className="ml-1.5 rounded-full bg-red-600 px-1.5 text-xs text-white">{critical}</span>}
              </button>
            ))}
          </nav>
          <div className="ml-auto flex flex-wrap items-center gap-2 text-sm">
            <label>Month <input type="month" className="field" value={month} onChange={e => e.target.value && setMonth(e.target.value)} /></label>
            {roster && <label title="Keep every day before this date as it is">Replan from <input type="date" className="field" value={from}
              min={`${month}-01`} max={roster.days.at(-1)} onChange={e => setFrom(e.target.value)} /></label>}
            <button className="btn btn-primary" disabled={busy} onClick={generate}>{busy ? 'Working…' : roster ? 'Regenerate' : 'Generate roster'}</button>
          </div>
        </div>
      </header>
      {message && (
        <div role="status" className={`mx-4 mt-3 flex justify-between rounded-md px-3 py-2 text-sm ${message.error ? 'bg-red-50 text-red-800' : 'bg-emerald-50 text-emerald-800'}`}>
          {message.text}<button aria-label="Dismiss" className="cursor-pointer" onClick={() => setMessage(null)}>✕</button>
        </div>
      )}
      <main className="p-4">
        <Page db={db} roster={roster} run={run} busy={busy} base={base} go={setPage} />
      </main>
    </div>
  )
}
