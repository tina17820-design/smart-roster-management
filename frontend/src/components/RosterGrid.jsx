import { processLabel, STATUS, weekday } from '../services/format'

export default function RosterGrid({ db, roster, employees, processIds, onSelect }) {
  const cells = Object.fromEntries(roster.entries.map(e => [`${e.employee_id}|${e.date}`, e]))
  const coverage = Object.fromEntries(roster.coverage.map(c => [`${c.process_id}|${c.date}`, c]))
  const flagged = new Set(roster.conflicts.filter(c => c.severity === 'CRITICAL' && c.employee_id).map(c => `${c.employee_id}|${c.date}`))
  const stick = 'sticky left-0 z-10 bg-white px-2 text-left whitespace-nowrap'
  return (
    <div className="max-h-[70vh] overflow-auto rounded-lg border border-slate-200 bg-white">
      <table className="border-separate border-spacing-0.5 text-center text-xs">
        <thead>
          <tr>
            <th className={`${stick} top-0 z-30`}>Name</th>
            {roster.days.map(d => (
              <th key={d} className={`sticky top-0 z-20 min-w-7 ${roster.holidays.includes(d) ? 'bg-violet-200' : weekday(d) === 'Sun' ? 'bg-slate-200' : 'bg-white'}`}>
                {Number(d.slice(8))}<div className="font-normal text-slate-500">{weekday(d).slice(0, 2)}</div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {processIds.map(p => (
            <tr key={`p${p}`}>
              <th className={`${stick} font-semibold`}>{processLabel(db, p)}</th>
              {roster.days.map(d => {
                const c = coverage[`${p}|${d}`]
                if (!c?.required) return <td key={d} className="text-slate-300" title="Closed">–</td>
                const ok = c.employee_ids.length >= c.required
                return <td key={d} className={`rounded font-semibold ${ok ? 'bg-emerald-50 text-emerald-700' : 'bg-red-600 text-white'}`}>{c.employee_ids.length}/{c.required}</td>
              })}
            </tr>
          ))}
          {employees.map(emp => (
            <tr key={emp.id}>
              <th className={`${stick} font-normal`}>{emp.name}</th>
              {roster.days.map(d => {
                const e = cells[`${emp.id}|${d}`]
                if (!e) return <td key={d} />
                const [code, cls, label] = STATUS[e.status]
                return (
                  <td key={d}>
                    <button onClick={() => onSelect(e)} title={`${emp.name}, ${d}: ${label}\n${e.process_ids.map(p => processLabel(db, p)).join('\n')}`}
                      className={`h-7 w-7 cursor-pointer rounded ${cls} ${e.manual ? 'ring-2 ring-indigo-500' : ''} ${flagged.has(`${emp.id}|${d}`) ? 'outline-2 outline-red-600' : ''}`}>
                      {code}
                    </button>
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
