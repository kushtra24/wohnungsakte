<script setup>
import BaseIcon from './BaseIcon.vue'

defineOptions({ inheritAttrs: false })
defineProps({
  label: { type: String, required: true }, // read by screen readers
  options: { type: Array, required: true }, // [{ value, label }]
  icon: { type: String, default: '' },
  tone: { type: String, default: 'surface' }, // surface | primary
})
const model = defineModel({ type: [String, Number] })

const tones = {
  surface: 'border-outline-variant bg-surface-low text-on-surface',
  primary: 'border-inverse-primary/40 bg-primary text-on-primary',
}
</script>

<template>
  <span class="relative inline-flex min-w-0 items-center rounded-full border" :class="[tones[tone], $attrs.class]">
    <BaseIcon v-if="icon" :name="icon" :size="16" class="pointer-events-none absolute left-3" />
    <select
      v-model="model"
      :aria-label="label"
      class="min-h-9 w-full min-w-0 appearance-none truncate rounded-full bg-transparent pr-8 text-label-sm"
      :class="icon ? 'pl-9' : 'pl-4'"
    >
      <option v-for="o in options" :key="o.value" :value="o.value" class="bg-surface-lowest text-on-surface">
        {{ o.label }}
      </option>
    </select>
    <BaseIcon name="expand_more" :size="16" class="pointer-events-none absolute right-3" />
  </span>
</template>
