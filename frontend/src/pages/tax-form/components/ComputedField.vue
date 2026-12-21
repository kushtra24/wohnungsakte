<script setup>
import { computed } from 'vue'
import BaseField from '@/components/base/BaseField.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import KzBadge from '@/components/base/KzBadge.vue'

const props = defineProps({ field: { type: Object, required: true } })
const text = computed(() => {
  if (!props.field.shown) return '—'
  return props.field.type === 'eur' ? `${props.field.shown} €` : props.field.shown
})
// stands out when something is missing or the result is a loss
const highlight = computed(() => (!props.field.shown && props.field.origin) || props.field.shown.startsWith('-'))
</script>

<template>
  <BaseField :id="`f-${field.key}`" :label="field.question" :hint="field.hint ?? ''">
    <template #label-end><KzBadge :kz="field.kz" /></template>
    <template #default="{ control }">
      <output
        :id="control.id"
        :aria-describedby="control['aria-describedby']"
        class="flex min-h-11 items-center justify-between gap-2 rounded-md border border-dashed px-4 py-2 text-base tabular-nums"
        :class="
          highlight
            ? 'border-warning bg-warning-container/40 text-on-warning-container'
            : 'border-outline-variant bg-surface-low'
        "
      >
        <span class="shrink-0">{{ text }}</span>
        <span class="flex min-w-0 items-center gap-1 text-right text-label-sm">
          {{ field.origin }}<BaseIcon name="lock" :size="16" />
        </span>
      </output>
    </template>
  </BaseField>
</template>
