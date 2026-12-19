import { ref, watch } from 'vue'
import { useYear } from './useYear'

/**
 * Data of the tax year chosen in the header, loaded again when it changes.
 * @template T
 * @param {(year: number) => Promise<T>} fetchYear
 */
export function useYearData(fetchYear) {
  const { year } = useYear()
  /** @type {import('vue').Ref<T|null>} */
  const data = ref(null)
  const error = ref('')

  async function load() {
    const wanted = year.value
    error.value = ''
    try {
      const result = await fetchYear(wanted)
      if (wanted === year.value) data.value = result // ignore answers for a year left meanwhile
    } catch (e) {
      if (wanted !== year.value) return
      data.value = null
      error.value = e.message
    }
  }
  watch(year, load, { immediate: true })

  return { year, data, error, load }
}
