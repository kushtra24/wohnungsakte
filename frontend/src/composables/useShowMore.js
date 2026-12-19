import { computed, ref } from 'vue'

/** The first `limit` entries of a list until `showAll` is set. `list` is a getter or ref. */
export function useShowMore(list, limit) {
  const showAll = ref(false)
  const all = computed(() => (typeof list === 'function' ? list() : list.value))
  const visible = computed(() => (showAll.value ? all.value : all.value.slice(0, limit)))
  const hidden = computed(() => all.value.length - visible.value.length)
  return { visible, hidden, showAll }
}
