import { useState } from 'react'
import { api } from '../services/api'

// Add / edit / delete for any master table. A field is { key, label, type, options, def, nullable }.
export default function ResourceTable({ title, path, rows, fields, run, note, deleteLabel = 'Delete' }) {
  const blank = () => Object.fromEntries(fields.map(f => [f.key, f.def ?? (f.type === 'select' && !f.nullable ? f.options[0]?.[0] : '')]))
  const [form, setForm] = useState(null)
  const show = (f, v) => f.options ? (f.options.find(o => o[0] === v)?.[1] ?? '—') : v === true ? 'Yes' : v === false ? 'No' : (v ?? '—')

  const submit = async e => {
    e.preventDefault()
    const body = Object.fromEntries(fields.map(f => {
      let v = form[f.key]
      if (f.options) v = f.options.find(o => String(o[0]) === String(v))?.[0] ?? null
      else if (f.type === 'number') v = Number(v)
      return [f.key, v]
    }))
    if (await run(() => form.id ? api.put(`/${path}/${form.id}`, body) : api.post(`/${path}`, body), 'Saved. Regenerate to apply it to the plan.')) setForm(null)
  }

  return (
    <section className="card">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="font-semibold">{title} <span className="font-normal text-slate-400">({rows.length})</span></h2>
        <button className="btn" onClick={() => setForm(blank())}>Add</button>
      </div>
      {note && <p className="mb-2 text-sm text-slate-500">{note}</p>}
      {form && (
        <form onSubmit={submit} className="mb-3 flex flex-wrap items-end gap-2 rounded-md bg-indigo-50 p-3 text-sm">
          {fields.map(f => (
            <label key={f.key} className="flex flex-col gap-1">{f.label}
              {f.options ? (
                <select className="field" value={String(form[f.key] ?? '')} onChange={e => setForm({ ...form, [f.key]: e.target.value })}>
                  {f.nullable && <option value="">—</option>}
                  {f.options.map(o => <option key={String(o[0])} value={String(o[0])}>{o[1]}</option>)}
                </select>
              ) : (
                <input className="field" type={f.type || 'text'} step="any" value={form[f.key] ?? ''} required={!f.nullable}
                  onChange={e => setForm({ ...form, [f.key]: e.target.value })} />
              )}
            </label>
          ))}
          <button className="btn btn-primary">{form.id ? 'Update' : 'Create'}</button>
          <button type="button" className="btn" onClick={() => setForm(null)}>Cancel</button>
        </form>
      )}
      <div className="max-h-96 overflow-auto">
        <table className="w-full text-left text-sm">
          <thead><tr className="sticky top-0 bg-white text-slate-500">{fields.map(f => <th key={f.key} className="py-1 pr-3 font-medium">{f.label}</th>)}<th /></tr></thead>
          <tbody>
            {rows.map(r => (
              <tr key={r.id} className="border-t border-slate-100">
                {fields.map(f => <td key={f.key} className="py-1 pr-3">{show(f, r[f.key])}</td>)}
                <td className="whitespace-nowrap text-right">
                  <button className="cursor-pointer px-2 text-indigo-700" onClick={() => setForm({ ...r })}>Edit</button>
                  <button className="cursor-pointer px-2 text-red-700" onClick={() => window.confirm(`${deleteLabel} this record?`) && run(() => api.del(`/${path}/${r.id}`))}>{deleteLabel}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
