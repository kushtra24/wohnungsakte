<script setup>
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseInput from '@/components/base/BaseInput.vue'

defineProps({ field: { type: Object, required: true } })
defineEmits(['show-page'])
const model = defineModel({ type: String, required: true })
</script>

<template>
  <div class="flex flex-col gap-1">
    <BaseInput v-model="model" :label="field.label" autocomplete="off" class="tabular-nums">
      <template #label-end><BaseBadge v-if="field.corrected" tone="info">korrigiert</BaseBadge></template>
    </BaseInput>
    <button
      v-if="field.page"
      type="button"
      class="flex min-h-11 items-start gap-1 py-2 text-left text-body text-on-surface-variant hover:text-primary"
      @click="$emit('show-page', field.page)"
    >
      <BaseIcon name="format_quote" :size="16" class="mt-0.5 text-primary" />
      <span class="min-w-0 wrap-break-word">
        <span class="underline">Seite {{ field.page }}</span>: „{{ field.quote }}“
      </span>
    </button>
    <p v-else class="py-2 text-body text-on-surface-variant">Nicht im Dokument gefunden.</p>
  </div>
</template>
