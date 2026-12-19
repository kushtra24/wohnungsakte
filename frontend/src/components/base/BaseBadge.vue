<script setup>
defineProps({ tone: { type: String, default: 'neutral' } }) // neutral | info | success | warning | error

const tones = {
  neutral: 'bg-surface-container text-on-surface-variant',
  info: 'bg-secondary-container text-on-secondary-container',
  success: 'bg-success-container text-on-success-container',
  warning: 'bg-warning-container text-on-warning-container',
  error: 'bg-error-container text-on-error-container',
}
</script>

<template>
  <span class="w-fit shrink-0 rounded-full px-2 py-0.5 text-label-sm tabular-nums" :class="tones[tone]">
    <slot />
  </span>
</template>
