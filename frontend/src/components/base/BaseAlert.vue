<script setup>
import BaseIcon from './BaseIcon.vue'

defineProps({ tone: { type: String, default: 'info' } }) // info | success | warning | error

const tones = {
  info: 'bg-secondary-container text-on-secondary-container',
  success: 'bg-success-container text-on-success-container',
  warning: 'bg-warning-container text-on-warning-container',
  error: 'bg-error-container text-on-error-container',
}
</script>

<template>
  <div
    :role="tone === 'error' ? 'alert' : 'status'"
    class="flex items-start gap-2 rounded-lg p-4 text-body"
    :class="tones[tone]"
  >
    <BaseIcon :name="tone === 'success' ? 'check_circle' : tone" />
    <div class="min-w-0 flex-1"><slot /></div>
  </div>
</template>
