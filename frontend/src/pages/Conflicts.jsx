import { useState } from 'react'
import { api } from '../services/api'

export default function Conflicts({ db, roster, run, base, busy }) {
  const [open, setOpen] = useState(null)
  const [options, setOptions] = useState([])
  const [showWarnings, setShowWarnings] = useState(false)
  if (!roster) return <p className="card">No roster for this month yet.</p>
  const list = roster.conflicts.filter(c => showWarnings || c.severity === 'CRITICAL')
    .sort((a, b) => a.severity.localeCompare(b.severity) || String(a.date).localeCompare(String(b.date)))
  const key = c => `${c.kind}|${c.date}|${c.process_id}|${c.employee_id}`
  const isGap = c => c.kind === 'NO_COVERAGE' || c.kind === 'UNDERSTAFFED'

  const find = async c => {
    const result = await run(() => api.get(`${base}/suggestions?process_id=${c.process_id}&date=${c.date}`))
    if (result) { setOptions(result); setOpen(key(c)) }
  }
  const assign = (c, o) => run(async () => {
    if (!o.role) await api.post('/assignments', { employee_id: o.employee_id, process_id: c.process_id, role: 'BACKUP' })
    const entry = roster.entries.find(e => e.employee_id === o.employee_id && e.date === c.date)
    const current = entry?.status === 'WORK' ? entry.process_ids : []
    await api.put(`${base}/entries`, { employee_id: o.employee_id, date: c.date, status: 'WORK', process_ids: [...current, c.process_id] })
  }, `${o.name} now covers it.`)

  return (
    <div className="space-y-2">
      <label className="text-sm"><input type="checkbox" checked={showWarnings} onChange={e => setShowWarnings(e.target.checked)} /> Show preference warnings ({roster.conflicts.filter(c => c.severity === 'WARNING').length})</label>
      {!list.length && <p className="card text-emerald-700">No critical conflicts. Every required process is covered.</p>}
      {list.map(c => (
        <div key={key(c)} className={`card text-sm ${c.severity === 'CRITICAL' ? 'border-l-4 border-l-red-600' : 'border-l-4 border-l-amber-400'}`}>
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-semibold">{c.kind.replaceAll('_', ' ')}</span><span>{c.message}</span>
            {isGap(c) && <button className="btn ml-auto" disabled={busy} onClick={() => find(c)}>Find cover</button>}
          </div>
          {open === key(c) && (
            <ul className="mt-2 space-y-1">
              {!options.length && <li>No one in this brand can take it. Add a backup assignment on the Brands page, or move the leave.</li>}
              {options.slice(0, 6).map(o => (
                <li key={o.employee_id} className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-1">
                  <strong>{o.name}</strong>
                  <span className="text-slate-500">{o.role ? o.role.toLowerCase() : 'same brand, not assigned'}{o.notes.length > 0 && ` · ${o.notes.join(', ')}`}</span>
                  <button className="btn ml-auto" disabled={busy || !o.feasible} onClick={() => assign(c, o)}>{o.feasible ? 'Assign' : 'Not possible'}</button>
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </div>
  )
}
