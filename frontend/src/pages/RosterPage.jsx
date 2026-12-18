import { useState } from 'react'
import RosterGrid from '../components/RosterGrid'
import EditPanel from '../components/EditPanel'
import { byId, processLabel, STATUS, weekday } from '../services/format'

const VIEWS = ['Company', 'Pod', 'Brand', 'Process', 'Employee']

export default function RosterPage(props) {
  const { db, roster } = props
  const [view, setView] = useState('Company')
  const [chosen, setChosen] = useState('')
  const [cell, setCell] = useState(null)
  if (!roster) return <p className="card">No roster for this month yet. Press “Generate roster”.</p>

  const options = {
    Company: [], Pod: db.pods, Brand: db.brands, Employee: db.employees.filter(e => e.active),
    Process: db.processes.map(p => ({ id: p.id, name: processLabel(db, p.id) })),
  }[view]
  const id = options.some(o => o.id === Number(chosen)) ? Number(chosen) : options[0]?.id
  const processIds = view === 'Brand' ? db.processes.filter(p => p.brand_id === id).map(p => p.id)
    : view === 'Process' ? [id] : []
  const assigned = new Set(db.assignments.filter(a => processIds.includes(a.process_id)).map(a => a.employee_id))
  const employees = db.employees.filter(e => e.active && (
    view === 'Company' || (view === 'Pod' && e.pod_id === id) || (view === 'Employee' && e.id === id) || assigned.has(e.id)))
  const lead = view === 'Pod' && byId(db.employees)[db.pods.find(p => p.id === id)?.lead_id]

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        {VIEWS.map(v => <button key={v} className={`btn ${view === v ? 'btn-primary' : ''}`} onClick={() => { setView(v); setChosen('') }}>{v}</button>)}
        {options.length > 0 && <select aria-label={view} className="field" value={id} onChange={e => setChosen(e.target.value)}>
          {options.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}</select>}
        {lead && <span className="text-sm text-slate-600">Pod lead: {lead.name}</span>}
      </div>
      <div className="flex flex-wrap gap-2 text-xs">
        {Object.values(STATUS).map(([code, cls, label]) => <span key={code} className={`rounded px-2 py-0.5 ${cls}`}>{code} = {label}</span>)}
        <span className="rounded px-2 py-0.5 ring-2 ring-indigo-500">Manual edit</span>
      </div>
      <RosterGrid db={db} roster={roster} employees={employees} processIds={processIds} onSelect={setCell} />
      {view === 'Employee' && (
        <div className="card text-sm">
          {roster.entries.filter(e => e.employee_id === id).sort((a, b) => a.date.localeCompare(b.date)).map(e => (
            <div key={e.date} className="flex gap-3 border-b border-slate-100 py-1">
              <span className="w-32">{weekday(e.date)} {e.date}</span><span className="w-24">{STATUS[e.status][2]}</span>
              <span className="text-slate-500">{e.process_ids.map(p => processLabel(db, p)).join(', ')}</span>
            </div>
          ))}
        </div>
      )}
      {cell && <EditPanel key={`${cell.employee_id}-${cell.date}`} {...props} cell={cell} close={() => setCell(null)} />}
    </div>
  )
}
