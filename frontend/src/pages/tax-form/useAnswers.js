import { computed, ref } from 'vue'
import { saveForm } from '@/api/forms'

/**
 * What the user has typed into a tax form, compared with what is saved.
 * @param {import('vue').Ref<import('@/api/forms').TaxForm|null>} data
 */
export function useAnswers(data) {
  const typed = ref({}) // key -> value, only fields that were touched
  const errors = ref({}) // key -> message from the last save
  const saving = ref(false)
  const saveError = ref('')

  const fields = computed(() => data.value?.sections.flatMap((s) => s.fields) ?? [])
  const values = computed(() => ({ ...Object.fromEntries(fields.value.map((f) => [f.key, f.value])), ...typed.value }))
  /** Follows the input, so e.g. the partner's fields appear as soon as "verheiratet" is chosen. */
  const applies = (field) =>
    Object.entries(field.only_if).every(([key, allowed]) => allowed.includes(values.value[key]))

  const changed = computed(() => fields.value.filter((f) => !f.readonly && applies(f) && values.value[f.key] !== f.value))
  const open = computed(() => fields.value.filter((f) => f.required && applies(f) && !values.value[f.key].trim()))

  function set(key, value) {
    typed.value[key] = value
    delete errors.value[key]
  }

  function reset() {
    typed.value = {}
    errors.value = {}
    saveError.value = ''
  }

  async function save() {
    if (saving.value) return
    const { form, year } = data.value
    const sent = Object.fromEntries(changed.value.map((f) => [f.key, values.value[f.key]]))
    saving.value = true
    saveError.value = ''
    try {
      const { errors: failed, ...result } = await saveForm(form, year, sent)
      if (data.value?.year !== year) return
      data.value = result
      errors.value = failed
      // keep what was refused and what was typed while saving
      typed.value = Object.fromEntries(
        Object.entries(typed.value).filter(([key, value]) => key in failed || value !== sent[key]),
      )
    } catch (e) {
      saveError.value = e.message
    } finally {
      saving.value = false
    }
  }

  return { values, errors, saving, saveError, changed, open, applies, set, save, reset }
}
