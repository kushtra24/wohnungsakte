<script setup>
defineProps({ kz: { type: String, default: null } })
</script>

<template>
  <span v-if="kz" class="shrink-0 rounded-sm bg-surface-container px-2 py-0.5 font-mono text-label-sm text-on-surface">
    KZ {{ kz }}
  </span>
</template>
