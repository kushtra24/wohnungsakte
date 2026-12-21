<script setup>
import { computed } from 'vue'
import BaseInput from '@/components/base/BaseInput.vue'
import BaseSelectField from '@/components/base/BaseSelectField.vue'
import KzBadge from '@/components/base/KzBadge.vue'

const props = defineProps({ field: { type: Object, required: true }, error: { type: String, default: '' } })
const model = defineModel({ type: String, required: true })

// The entries of the page Einnahmen & Ausgaben fill a field until the user types another amount.
const booked = computed(() => {
  const { booked: sum, shown } = props.field
  if (!sum) return ''
  return sum === shown ? 'Summe deiner Einträge in Einnahmen & Ausgaben.' : `Deine Einträge in Einnahmen & Ausgaben ergeben ${sum} €. Leer lassen, um das zu verwenden.`
})
const common = computed(() => ({
  id: `f-${props.field.key}`,
  label: props.field.question,
  required: props.field.required,
  hint: [booked.value, props.field.hint].filter(Boolean).join(' '),
  error: props.error,
}))
const inputs = {
  eur: { inputmode: 'decimal', placeholder: '0,00' },
  count: { inputmode: 'numeric', placeholder: '0' },
  digits: { inputmode: 'numeric' },
  date: { placeholder: 'TT.MM.JJJJ' },
}
</script>

<template>
  <BaseSelectField
    v-if="field.type === 'choice'"
    v-model="model"
    v-bind="common"
    :options="[{ value: '', label: '—' }, ...field.choices]"
  >
    <template #label-end><KzBadge :kz="field.kz" /></template>
  </BaseSelectField>
  <BaseInput v-else v-model="model" v-bind="{ ...common, ...inputs[field.type] }" autocomplete="off">
    <template #label-end><KzBadge :kz="field.kz" /></template>
  </BaseInput>
</template>
