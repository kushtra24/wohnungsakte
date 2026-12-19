<script setup>
import BaseCopyButton from '@/components/base/BaseCopyButton.vue'
import KzBadge from './KzBadge.vue'

defineProps({ field: { type: Object, required: true } })
</script>

<template>
  <li class="flex items-center justify-between gap-2 p-4">
    <div class="flex min-w-0 flex-col items-start gap-1">
      <KzBadge :kz="field.kz" />
      <span class="text-body wrap-break-word text-on-surface-variant">{{ field.label }}</span>
      <span class="max-w-full text-title wrap-break-word tabular-nums">{{ field.shown }}</span>
    </div>
    <BaseCopyButton :text="field.shown" :label="field.label" />
  </li>
</template>
