export const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
export const STATUS = {
  WORK: ['W', 'bg-emerald-100 text-emerald-800', 'Working'],
  WEEKLY_OFF: ['O', 'bg-slate-100 text-slate-500', 'Weekly off'],
  HOLIDAY: ['H', 'bg-violet-100 text-violet-800', 'Holiday'],
  LEAVE: ['L', 'bg-amber-200 text-amber-900', 'Leave'],
  COMP_OFF: ['C', 'bg-sky-200 text-sky-900', 'Comp-off'],
  UNAVAILABLE: ['U', 'bg-rose-200 text-rose-900', 'Unavailable'],
}
export const SHIFTS = [['GENERAL', 'General 09:00-18:00'], ['MORNING', 'Morning 06:00-14:00'], ['EVENING', 'Evening 14:00-22:00']]
export const weekday = iso => WEEKDAYS[(new Date(iso + 'T00:00:00Z').getUTCDay() + 6) % 7]
export const byId = list => Object.fromEntries(list.map(x => [x.id, x]))
export const processLabel = (db, id) => {
  const p = db.processes.find(x => x.id === id)
  const tag = !p || p.shift === 'GENERAL' || !p.shift ? '' : ` (${p.shift[0] + p.shift.slice(1).toLowerCase()})`
  return p ? `${db.brands.find(b => b.id === p.brand_id)?.name} ${p.name}${tag}` : `Process ${id}`
}
