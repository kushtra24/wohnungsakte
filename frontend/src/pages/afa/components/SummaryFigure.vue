<script setup>
defineProps({ label: { type: String, required: true }, value: { type: String, required: true } })
</script>

<template>
  <p class="flex flex-col">
    <span class="text-label-sm text-inverse-primary">{{ label }}</span>
    <span class="text-title tabular-nums">{{ value }}</span>
  </p>
</template>
