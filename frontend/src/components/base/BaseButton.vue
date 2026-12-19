<script setup>
import BaseIcon from './BaseIcon.vue'

defineProps({
  variant: { type: String, default: 'primary' }, // primary | surface | outline | ghost | danger
  icon: { type: String, default: '' },
  type: { type: String, default: 'button' },
  loading: Boolean,
  disabled: Boolean,
})

const variants = {
  primary: 'bg-primary text-on-primary hover:bg-primary-container',
  surface: 'bg-surface-lowest text-on-surface hover:bg-surface-low',
  outline: 'border border-outline-variant text-on-surface-variant hover:bg-surface-low',
  danger: 'bg-error-container text-on-error-container hover:bg-error-container/70',
  ghost: 'text-primary hover:bg-surface-low',
}
</script>

<template>
  <button
    :type="type"
    :disabled="disabled || loading"
    :aria-busy="loading || undefined"
    class="inline-flex min-h-11 items-center justify-center gap-1 rounded-full px-4 py-2 text-label transition-colors duration-100 disabled:opacity-60"
    :class="variants[variant]"
  >
    <BaseIcon v-if="loading" name="progress_activity" :size="18" class="animate-spin" />
    <BaseIcon v-else-if="icon" :name="icon" :size="18" />
    <slot />
  </button>
</template>
