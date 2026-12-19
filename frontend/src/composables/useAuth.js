import { readonly, ref } from 'vue'

// Fake login: any input works and nothing is checked. It only decides which page is shown,
// it does NOT protect the API or the documents.
const KEY = 'wohnungsakte.user'

export const DEMO = { login: 'max@example.com', password: 'demo1234', name: 'Max Muster' }

const user = ref(JSON.parse(localStorage.getItem(KEY) ?? 'null'))

export function useAuth() {
  function login(name) {
    user.value = { name: name === DEMO.login ? DEMO.name : name }
    localStorage.setItem(KEY, JSON.stringify(user.value))
  }

  function logout() {
    user.value = null
    localStorage.removeItem(KEY)
  }

  return { user: readonly(user), login, logout }
}
