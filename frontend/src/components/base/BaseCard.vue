<script setup>
defineProps({ as: { type: [String, Object], default: 'div' } })
</script>

<template>
  <component :is="as" class="rounded-xl border border-outline-variant bg-surface-lowest">
    <slot />
  </component>
</template>
