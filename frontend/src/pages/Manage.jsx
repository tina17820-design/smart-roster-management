import { useState } from 'react'
import ResourceTable from '../components/ResourceTable'
import { processLabel, SHIFTS, WEEKDAYS } from '../services/format'

const names = list => list.map(x => [x.id, x.name])
const days = WEEKDAYS.map((d, i) => [i, d])
const yesNo = [[true, 'Yes'], [false, 'No']]

export function Team({ db, run }) {
  const employees = names(db.employees)
  return (
    <div className="space-y-4">
      <ResourceTable title="Employees" path="employees" rows={db.employees} run={run} deleteLabel="Deactivate" fields={[
        { key: 'name', label: 'Name' }, { key: 'email', label: 'Email', type: 'email' },
        { key: 'pod_id', label: 'Pod', type: 'select', options: names(db.pods) },
        { key: 'weekly_offs', label: 'Offs per week', type: 'number', def: 1 },
        { key: 'preferred_off', label: 'Preferred off', options: days, nullable: true },
        { key: 'capacity', label: 'Daily capacity', type: 'number', def: 1 },
        { key: 'active', label: 'Active', options: yesNo, def: true },
      ]} />
      <ResourceTable title="Pods" path="pods" rows={db.pods} run={run} fields={[
        { key: 'name', label: 'Pod' }, { key: 'lead_id', label: 'Pod lead', options: employees, nullable: true },
      ]} />
    </div>
  )
}

export function Brands({ db, run }) {
  const [brand, setBrand] = useState('')
  const inBrand = p => !brand || p.brand_id === Number(brand)
  const processes = db.processes.filter(inBrand)
  const ids = new Set(processes.map(p => p.id))
  const processOptions = processes.map(p => [p.id, processLabel(db, p.id)])
  const brandOptions = names(db.brands.filter(b => !brand || b.id === Number(brand)))
  return (
    <div className="space-y-4">
      <label className="text-sm">Show brand <select className="field" value={brand} onChange={e => setBrand(e.target.value)}>
        <option value="">All brands</option>{db.brands.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}</select></label>
      <ResourceTable key={`b${brand}`} title="Brands" path="brands" run={run} rows={db.brands.filter(b => !brand || b.id === Number(brand))} fields={[
        { key: 'name', label: 'Brand' }, { key: 'priority', label: 'Priority (3 = highest)', type: 'number', def: 1 },
      ]} />
      <ResourceTable key={`p${brand}`} title="Processes" path="processes" run={run} rows={processes} fields={[
        { key: 'brand_id', label: 'Brand', type: 'select', options: brandOptions },
        { key: 'name', label: 'Process' }, { key: 'effort', label: 'Share of a day', type: 'number', def: 0.3 },
        { key: 'shift', label: 'Shift', type: 'select', options: SHIFTS },
      ]} />
      <ResourceTable key={`r${brand}`} title="Working-day rules" path="rules" run={run} rows={db.rules.filter(inBrand)}
        note="No process = brand default. A weekday changes only the minimum staff on that day."
        fields={[
          { key: 'brand_id', label: 'Brand', type: 'select', options: brandOptions },
          { key: 'process_id', label: 'Process', options: processOptions, nullable: true },
          { key: 'weekday', label: 'Weekday', options: days, nullable: true },
          { key: 'calendar', label: 'Operates', type: 'select', options: [['ALL_DAYS', 'All 365 days'], ['EXCEPT_HOLIDAYS', 'Except public holidays'], ['EXCEPT_SUNDAYS_AND_HOLIDAYS', 'Except Sundays and holidays']] },
          { key: 'min_staff', label: 'Minimum staff', type: 'number', def: 1 },
        ]} />
      <ResourceTable key={`a${brand}`} title="Assignments" path="assignments" run={run} rows={db.assignments.filter(a => ids.has(a.process_id))}
        note="Primary owns the process. Backup only steps in to close a gap. A person can own processes on one shift only."
        fields={[
          { key: 'employee_id', label: 'Employee', type: 'select', options: names(db.employees.filter(e => e.active)) },
          { key: 'process_id', label: 'Process', type: 'select', options: processOptions },
          { key: 'role', label: 'Role', type: 'select', options: [['PRIMARY', 'Primary'], ['BACKUP', 'Backup']] },
        ]} />
    </div>
  )
}

export function TimeOff({ db, run }) {
  const who = { key: 'employee_id', label: 'Employee', type: 'select', options: names(db.employees.filter(e => e.active)) }
  return (
    <div className="space-y-4">
      <ResourceTable title="Leaves and comp-offs" path="leaves" rows={db.leaves} run={run} note="Only approved entries affect the roster." fields={[
        who, { key: 'start_date', label: 'From', type: 'date' }, { key: 'end_date', label: 'To', type: 'date' },
        { key: 'kind', label: 'Type', type: 'select', options: [['LEAVE', 'Planned leave'], ['COMP_OFF', 'Comp-off']] },
        { key: 'status', label: 'Status', type: 'select', options: [['APPROVED', 'Approved'], ['PENDING', 'Pending'], ['REJECTED', 'Rejected']] },
      ]} />
      <ResourceTable title="Unavailable dates" path="availability" rows={db.availability} run={run} fields={[
        who, { key: 'date', label: 'Date', type: 'date' }, { key: 'reason', label: 'Reason', nullable: true },
      ]} />
      <ResourceTable title="Public holidays" path="holidays" rows={db.holidays} run={run} fields={[
        { key: 'date', label: 'Date', type: 'date' }, { key: 'name', label: 'Holiday' },
      ]} />
    </div>
  )
}
