import { useState } from 'react'
import { api } from '../services/api'
import { processLabel, STATUS } from '../services/format'

export default function EditPanel({ db, run, base, cell, close, busy }) {
  const [status, setStatus] = useState(cell.status)
  const [ids, setIds] = useState(cell.process_ids)
  const [impact, setImpact] = useState(null)
  const own = db.assignments.filter(a => a.employee_id === cell.employee_id)
  const name = db.employees.find(e => e.id === cell.employee_id)?.name
  const body = preview => ({ employee_id: cell.employee_id, date: cell.date, status, preview, process_ids: status === 'WORK' ? ids : [] })

  const change = (next, nextIds = ids) => { setStatus(next); setIds(nextIds); setImpact(null) }
  const pick = next => change(next, next === 'WORK' && !ids.length ? own.filter(a => a.role === 'PRIMARY').map(a => a.process_id) : ids)
  const check = async () => {
    const result = await run(() => api.put(`${base}/entries`, body(true)))
    if (result) setImpact(result)
  }
  const save = async () => { if (await run(() => api.put(`${base}/entries`, body(false)), 'Change saved.')) close() }

  return (
    <aside className="fixed inset-y-0 right-0 z-40 w-full max-w-sm overflow-auto border-l border-slate-200 bg-white p-4 shadow-xl">
      <div className="mb-3 flex justify-between"><h2 className="font-semibold">{name} · {cell.date}</h2>
        <button className="btn" onClick={close}>Close</button></div>
      <label className="block text-sm">Status
        <select className="field mt-1 w-full" value={status} onChange={e => pick(e.target.value)}>
          {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v[2]}</option>)}
        </select>
      </label>
      {status === 'WORK' && (
        <fieldset className="mt-3 text-sm">
          <legend className="mb-1">Covers</legend>
          {own.map(a => (
            <label key={a.id} className="flex gap-2 py-0.5">
              <input type="checkbox" checked={ids.includes(a.process_id)}
                onChange={e => change(status, e.target.checked ? [...ids, a.process_id] : ids.filter(x => x !== a.process_id))} />
              {processLabel(db, a.process_id)} <span className="text-slate-400">{a.role.toLowerCase()}</span>
            </label>
          ))}
        </fieldset>
      )}
      <div className="mt-4 flex gap-2">
        <button className="btn" disabled={busy} onClick={check}>Check impact</button>
        <button className="btn btn-primary" disabled={busy} onClick={save}>Save change</button>
      </div>
      {impact && (
        <div className="mt-4 text-sm">
          {!impact.introduced.length && !impact.resolved.length && <p>No new conflicts and none resolved.</p>}
          {impact.introduced.length > 0 && <><h3 className="font-semibold text-red-700">Would introduce</h3><ul className="list-disc pl-5">{impact.introduced.map(m => <li key={m}>{m}</li>)}</ul></>}
          {impact.resolved.length > 0 && <><h3 className="mt-2 font-semibold text-emerald-700">Would resolve</h3><ul className="list-disc pl-5">{impact.resolved.map(m => <li key={m}>{m}</li>)}</ul></>}
        </div>
      )}
    </aside>
  )
}
