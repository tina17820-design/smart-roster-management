import { useState } from 'react'
import { api } from '../services/api'
import { byId, processLabel, weekday } from '../services/format'

export default function Dashboard({ db, roster, run, base, go }) {
  const [day, setDay] = useState('')
  if (!roster) return <p className="card">No roster for this month yet. Press “Generate roster”.</p>
  const date = roster.days.includes(day) ? day : roster.days[0]
  const emps = byId(db.employees)
  const critical = roster.conflicts.filter(c => c.severity === 'CRITICAL').length
  const required = roster.coverage.filter(c => c.required > 0)
  const met = required.filter(c => c.employee_ids.length >= c.required).length
  const today = required.filter(c => c.date === date)
    .sort((a, b) => (a.employee_ids.length >= a.required) - (b.employee_ids.length >= b.required))
  const working = roster.entries.filter(e => e.date === date && e.status === 'WORK').length

  const pods = db.pods.filter(p => db.employees.some(e => e.active && e.pod_id === p.id))
  const approved = Object.fromEntries(roster.approvals.map(a => [a.pod_id, a]))
  const waiting = pods.filter(p => !approved[p.id])
  const publish = () => {
    if (critical && !window.confirm(`${critical} critical conflicts remain. Publish anyway?`)) return
    run(() => api.post(`${base}/publish?acknowledge=${critical > 0}`), 'Roster published.')
  }
  const approve = async pod => {
    const first = await run(() => api.post(`${base}/approvals/${pod.id}`), `${pod.name} approved.`)
    if (first) return
    // A 409 means critical conflicts involve this pod: ask before overriding.
    if (window.confirm(`${pod.name} has critical conflicts. Approve anyway?`))
      run(() => api.post(`${base}/approvals/${pod.id}?acknowledge=true`), `${pod.name} approved with open conflicts.`)
  }
  const stats = [
    ['Required slots covered', `${required.length ? Math.floor((met / required.length) * 1000) / 10 : 100}%`],
    ['Critical conflicts', critical],
    ['Preferred offs missed', `${roster.fairness.total} · worst ${roster.fairness.max}`],
    ['Active employees', db.employees.filter(e => e.active).length],
  ]
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {stats.map(([label, value]) => (
          <div key={label} className="card"><div className="text-xs text-slate-500">{label}</div>
            <div className={`text-2xl font-semibold ${label === 'Critical conflicts' && value ? 'text-red-600' : ''}`}>{value}</div></div>
        ))}
      </div>
      <div className="card flex flex-wrap items-center gap-3">
        <span className="text-sm">Status: <strong>{roster.status}</strong></span>
        <button className="btn btn-primary" onClick={publish} disabled={roster.status === 'PUBLISHED' || waiting.length > 0}
          title={waiting.length ? `Waiting for: ${waiting.map(p => p.name).join(', ')}` : ''}>Publish</button>
        {waiting.length > 0 && <span className="text-sm text-amber-700">Needs approval from {waiting.length} pod lead{waiting.length > 1 ? 's' : ''}</span>}
        {critical > 0 && <button className="btn" onClick={() => go('Conflicts')}>Resolve conflicts</button>}
        <a className="btn" href={`/api${base}/export.csv`}>Export CSV</a>
        <button className="btn" onClick={() => window.confirm('Allow regeneration to change your manual edits?') && run(() => api.del(`${base}/entries/manual`), 'Manual edits released.')}>Release manual edits</button>
        <button className="btn ml-auto" onClick={() => window.confirm('Restore the original sample data? All changes are lost.') && run(() => api.post('/reset'), 'Sample data restored.')}>Reset demo data</button>
      </div>
      <div className="card">
        <h2 className="mb-1 font-semibold">Pod lead approval</h2>
        <p className="mb-2 text-sm text-slate-500">Each pod lead signs off on their team's schedule before it can be published. Any change to a pod's schedule withdraws that approval. There is no login yet, so the manager records the sign-off on the lead's behalf.</p>
        <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-4">
          {pods.map(p => {
            const a = approved[p.id]
            const lead = emps[p.lead_id]?.name
            return (
              <div key={p.id} className={`rounded-md border p-2 text-sm ${a ? 'border-emerald-300 bg-emerald-50' : 'border-slate-200'}`}>
                <div className="font-medium">{p.name}</div>
                <div className="text-slate-500">Lead: {lead || 'not set'}</div>
                <div className={a ? 'text-emerald-700' : 'text-amber-700'}>{a ? `Approved by ${lead}` : 'Awaiting approval'}</div>
                <button className="btn mt-1" disabled={!lead} onClick={() => a ? run(() => api.del(`${base}/approvals/${p.id}`), `${p.name} approval withdrawn.`) : approve(p)}>
                  {a ? 'Withdraw' : `Approve as ${lead || 'lead'}`}</button>
              </div>
            )
          })}
        </div>
      </div>
      <div className="card">
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <h2 className="font-semibold">Coverage on</h2>
          <input type="date" className="field" value={date} min={roster.days[0]} max={roster.days.at(-1)} onChange={e => setDay(e.target.value)} />
          <span className="text-sm text-slate-500">{weekday(date)}{roster.holidays.includes(date) && ' · public holiday'} · {working} people working</span>
        </div>
        <div className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
          {today.map(c => {
            const ok = c.employee_ids.length >= c.required
            return (
              <div key={c.process_id} className={`rounded-md border p-2 text-sm ${ok ? 'border-slate-200' : 'border-red-300 bg-red-50'}`}>
                <div className="flex justify-between font-medium"><span>{processLabel(db, c.process_id)}</span>
                  <span className={ok ? 'text-emerald-700' : 'text-red-700'}>{c.employee_ids.length}/{c.required}</span></div>
                <div className="text-slate-500">{c.employee_ids.map(id => emps[id]?.name).join(', ') || 'Nobody'}</div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
