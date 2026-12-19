<script setup>
defineProps({ to: { type: Object, required: true }, meta: { type: String, required: true }, current: Boolean })
</script>

<template>
  <RouterLink
    :to="to"
    :aria-current="current ? 'page' : undefined"
    class="flex shrink-0 flex-col gap-1 rounded-lg border border-transparent p-2 hover:bg-surface-low aria-[current=page]:border-outline-variant aria-[current=page]:bg-surface-container"
  >
    <span class="line-clamp-2 text-title wrap-anywhere"><slot /></span>
    <span v-if="$slots.detail" class="line-clamp-3 text-body wrap-anywhere text-on-surface-variant"><slot name="detail" /></span>
    <span class="text-body text-on-surface-variant tabular-nums">{{ meta }}</span>
  </RouterLink>
</template>
