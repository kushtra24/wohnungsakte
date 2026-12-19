<script setup>
import BaseField from './BaseField.vue'

defineOptions({ inheritAttrs: false })
defineProps({
  label: { type: String, required: true },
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
      <!-- 16px text: iOS zooms into smaller inputs -->
      <input
        v-bind="{ ...$attrs, ...control }"
        v-model="model"
        class="min-h-11 w-full rounded-md border border-outline-variant bg-surface-lowest px-4 text-base aria-invalid:border-error"
      />
    </template>
  </BaseField>
</template>
