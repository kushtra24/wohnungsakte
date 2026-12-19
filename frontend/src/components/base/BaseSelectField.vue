<script setup>
import BaseField from './BaseField.vue'
import BaseIcon from './BaseIcon.vue'

// Form field with a visible label. The small pill without one is BaseSelect.
defineProps({
  label: { type: String, required: true },
  options: { type: Array, required: true }, // [{ value, label, disabled? }]
  id: { type: String, default: '' },
  required: Boolean,
  hint: { type: String, default: '' },
  error: { type: String, default: '' },
})
const model = defineModel({ type: [String, Number] })
</script>

<template>
  <BaseField :id="id" :label="label" :required="required" :hint="hint" :error="error">
    <template #label-end><slot name="label-end" /></template>
    <template #default="{ control }">
      <span class="relative flex items-center">
        <select
          v-bind="control"
          v-model="model"
          class="min-h-11 w-full appearance-none truncate rounded-md border border-outline-variant bg-surface-lowest pr-10 pl-4 text-base aria-invalid:border-error"
        >
          <option v-for="o in options" :key="o.value" :value="o.value" :disabled="o.disabled">{{ o.label }}</option>
        </select>
        <BaseIcon name="expand_more" class="pointer-events-none absolute right-3 text-on-surface-variant" />
      </span>
    </template>
  </BaseField>
</template>
