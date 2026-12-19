<script setup>
import { computed, useId } from 'vue'

// Label, hint and error around any form control. The slot gets what the control has to bind.
const props = defineProps({
  label: { type: String, required: true },
  id: { type: String, default: '' },
  required: Boolean,
  hint: { type: String, default: '' },
  error: { type: String, default: '' },
})
const fallbackId = useId()
const control = computed(() => {
  const id = props.id || fallbackId
  return {
    id,
    required: props.required || undefined,
    'aria-describedby': props.error || props.hint ? `${id}-text` : undefined,
    'aria-invalid': props.error ? true : undefined,
  }
})
</script>

<template>
  <div class="flex flex-col gap-1">
    <div class="flex items-start justify-between gap-2">
      <label :for="control.id" class="min-w-0 text-label wrap-break-word">
        {{ label }} <span v-if="required" class="text-error" aria-hidden="true">*</span>
      </label>
      <slot name="label-end" />
    </div>
    <slot :control="control" />
    <div v-if="error || hint" :id="`${control.id}-text`" class="text-body">
      <p v-if="error" class="text-error">{{ error }}</p>
      <p v-if="hint" class="text-pretty text-on-surface-variant">{{ hint }}</p>
    </div>
  </div>
</template>
