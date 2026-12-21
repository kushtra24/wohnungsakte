<script setup>
defineProps({ title: { type: String, required: true } })
</script>

<template>
  <div class="flex flex-wrap items-center justify-between gap-2">
    <h2 class="flex min-w-0 items-center gap-2 font-display text-headline">
      <slot name="icon" /><span class="min-w-0 wrap-anywhere hyphens-auto">{{ title }}</span>
    </h2>
    <slot />
  </div>
</template>
