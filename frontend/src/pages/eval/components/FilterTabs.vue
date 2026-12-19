<script setup>
defineProps({ tabs: { type: Array, required: true } }) // [{ value, label, count }]
const model = defineModel({ type: String, required: true })
</script>

<template>
  <div
    role="group"
    aria-label="Fotos filtern"
    class="flex w-full gap-1 rounded-full border border-outline-variant bg-surface-lowest p-1 sm:w-fit"
  >
    <button
      v-for="tab in tabs"
      :key="tab.value"
      type="button"
      :aria-pressed="tab.value === model"
      class="min-h-9 flex-1 rounded-full px-3 text-label whitespace-nowrap text-on-surface-variant tabular-nums hover:bg-surface-low aria-pressed:bg-inverse-surface aria-pressed:text-inverse-on-surface sm:px-4"
      @click="model = tab.value"
    >
      {{ tab.label }} {{ tab.count }}
    </button>
  </div>
</template>
