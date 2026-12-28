<script setup>
import { ref, computed, onMounted } from 'vue'
import { api, setToken } from './api.js'

const me = ref(JSON.parse(localStorage.getItem('me') || 'null'))
const users = ref([])
const error = ref('')
const notice = ref('')
const loginForm = ref({ username: '', password: '' })
const form = ref({ id: null, username: '', displayName: '', email: '', role: 'USER', password: '' })
const isAdmin = computed(() => me.value?.role === 'ADMIN')
const csvText = ref('username,displayName,email,role,password\n')
const importReport = ref(null)

async function guard(fn) {
  error.value = ''
  try { await fn() } catch (e) { error.value = e.message }
}
async function login() {
  await guard(async () => {
    const r = await api.login(loginForm.value.username, loginForm.value.password)
    setToken(r.token)
    me.value = { username: r.username, role: r.role }
    localStorage.setItem('me', JSON.stringify(me.value))
    await load()
  })
}
function logout() {
  setToken(''); me.value = null; users.value = []
  localStorage.removeItem('me')
}
async function load() { users.value = await api.listUsers() }
function edit(u) { form.value = { ...u, password: '' } }
function resetForm() {
  form.value = { id: null, username: '', displayName: '', email: '', role: 'USER', password: '' }
}
async function save() {
  await guard(async () => {
    if (form.value.id) await api.updateUser(form.value.id, form.value)
    else await api.createUser(form.value)
    notice.value = 'Saved.'
    resetForm(); await load()
  })
}
async function remove(u) {
  if (!confirm(`Delete ${u.username}?`)) return
  await guard(async () => { await api.deleteUser(u.id); await load() })
}
async function onCsvFile(event) {
  const file = event.target.files[0]
  if (file) csvText.value = await file.text()
}
async function runImport() {
  importReport.value = null
  await guard(async () => {
    importReport.value = await api.importCsv(csvText.value)
    notice.value = `Imported ${importReport.value.imported} of ${importReport.value.total} rows.`
    await load()
  })
}

onMounted(() => { if (me.value) guard(load) })
</script>

<template>
  <h1>User Management</h1>
  <p v-if="error" class="error">{{ error }}</p>
  <p v-if="notice" class="ok">{{ notice }}</p>

  <section v-if="!me">
    <h2>Login</h2>
    <input v-model="loginForm.username" placeholder="username" />
    <input v-model="loginForm.password" type="password" placeholder="password" />
    <button @click="login">Login</button>
    <p>Demo: admin / Admin123! &nbsp;·&nbsp; alice / Alice123!</p>
  </section>

  <template v-else>
    <p>Signed in as <b>{{ me.username }}</b> ({{ me.role }})
      <button @click="logout">Logout</button></p>

    <table>
      <thead><tr><th>ID</th><th>Username</th><th>Display name</th><th>Email</th><th>Role</th><th v-if="isAdmin"></th></tr></thead>
      <tbody>
        <tr v-for="u in users" :key="u.id">
          <td>{{ u.id }}</td><td>{{ u.username }}</td><td>{{ u.displayName }}</td>
          <td>{{ u.email }}</td><td>{{ u.role }}</td>
          <td v-if="isAdmin">
            <button @click="edit(u)">Edit</button>
            <button @click="remove(u)">Delete</button>
          </td>
        </tr>
      </tbody>
    </table>

    <section v-if="isAdmin">
      <h2>{{ form.id ? 'Edit user' : 'Create user' }}</h2>
      <input v-model="form.username" placeholder="username" />
      <input v-model="form.displayName" placeholder="display name" />
      <input v-model="form.email" placeholder="email" />
      <select v-model="form.role"><option>USER</option><option>ADMIN</option></select>
      <input v-model="form.password" type="password"
             :placeholder="form.id ? 'password (blank = keep)' : 'password'" />
      <button @click="save">Save</button>
      <button v-if="form.id" @click="resetForm">Cancel</button>
    </section>

    <section v-if="isAdmin">
      <h2>Bulk import (CSV)</h2>
      <p>Header: <code>username,displayName,email,role,password</code>.
         Valid rows are imported; failed rows are reported below.</p>
      <input type="file" accept=".csv,text/csv" @change="onCsvFile" />
      <br />
      <textarea v-model="csvText" rows="8" cols="80"></textarea>
      <br />
      <button @click="runImport">Import</button>
      <div v-if="importReport">
        <p>Total {{ importReport.total }} · Imported {{ importReport.imported }}
           · Failed {{ importReport.failed }}</p>
        <ul v-if="importReport.errors.length">
          <li v-for="e in importReport.errors" :key="e.row">
            Row {{ e.row }} ({{ e.username }}): {{ e.reason }}
          </li>
        </ul>
      </div>
    </section>

  </template>
</template>
