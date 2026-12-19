<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import BaseSelect from '@/components/base/BaseSelect.vue'
import { useYear } from '@/composables/useYear'

const { year, setYear, thisYear } = useYear()

const options = computed(() => {
  const years = Array.from({ length: 7 }, (_, i) => thisYear + 1 - i) // next year back to five years ago
  if (!years.includes(year.value)) years.push(year.value)
  return years.sort((a, b) => b - a).map((y) => ({ value: y, label: String(y) }))
})

const selected = ref(year.value)
watch(year, (y) => (selected.value = y))

async function change(value) {
  selected.value = value
  if (setYear(value)) return
  await nextTick() // let the select show the refused year first, otherwise it would not jump back
  selected.value = year.value
}
</script>

<template>
  <BaseSelect
    :model-value="selected"
    label="Steuerjahr wählen"
    icon="calendar_today"
    :options="options"
    class="tabular-nums"
    @update:model-value="change"
  />
</template>
