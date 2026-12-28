// Thin fetch wrapper for the API contract in TASK.md.
let token = localStorage.getItem('token') || ''

export function setToken(t) {
  token = t
  if (t) localStorage.setItem('token', t)
  else localStorage.removeItem('token')
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) }
  if (token) headers.Authorization = `Bearer ${token}`
  if (options.json) headers['Content-Type'] = 'application/json'
  const res = await fetch(path, {
    method: options.method || 'GET',
    headers,
    body: options.json ? JSON.stringify(options.json) : options.body
  })
  const text = await res.text()
  const data = text ? JSON.parse(text) : null
  if (!res.ok) throw new Error((data && data.error) || `HTTP ${res.status}`)
  return data
}

export const api = {
  login: (username, password) =>
    request('/api/auth/login', { method: 'POST', json: { username, password } }),
  listUsers: () => request('/api/users'),
  createUser: (u) => request('/api/users', { method: 'POST', json: u }),
  updateUser: (id, u) => request(`/api/users/${id}`, { method: 'PUT', json: u }),
  deleteUser: (id) => request(`/api/users/${id}`, { method: 'DELETE' }),
  // Requirement change: raw CSV bulk import (admin only).
  importCsv: (csvText) =>
    request('/api/users/import', {
      method: 'POST',
      headers: { 'Content-Type': 'text/csv' },
      body: csvText
    })
}
