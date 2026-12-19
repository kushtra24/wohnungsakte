import { readonly, ref } from 'vue'

// The tax year chosen in the header. It applies to every page and is remembered in this browser.
const KEY = 'wohnungsakte.year'
const thisYear = new Date().getFullYear()

const year = ref(Number(localStorage.getItem(KEY)) || thisYear)
let guard = null

export function useYear() {
  /** @returns {boolean} false if the page refused, e.g. because of unsaved input */
  function setYear(value) {
    if (value === year.value) return true
    if (guard && !guard()) return false
    year.value = value
    localStorage.setItem(KEY, value)
    return true
  }

  /** Asks `mayChange` before every change; null removes it. One page at a time. */
  function guardYear(mayChange) {
    guard = mayChange
  }

  return { year: readonly(year), setYear, guardYear, thisYear }
}
