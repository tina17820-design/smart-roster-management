async function request(path, method = 'GET', body) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map(d => d.msg).join('; ') : data.detail
    throw Object.assign(new Error(detail || res.statusText), { status: res.status })
  }
  return data
}

export const api = {
  get: p => request(p),
  post: (p, b) => request(p, 'POST', b),
  put: (p, b) => request(p, 'PUT', b),
  del: p => request(p, 'DELETE'),
}

export const RESOURCES = ['employees', 'pods', 'brands', 'processes', 'assignments', 'rules', 'leaves', 'availability', 'holidays']
