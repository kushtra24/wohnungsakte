<script setup>
import { computed } from 'vue'
import BaseIcon from '@/components/base/BaseIcon.vue'

const year = defineModel({ type: Number, required: true })
const years = computed(() => [year.value - 1, year.value, year.value + 1])
const arrow = 'flex size-9 items-center justify-center rounded-full text-on-surface-variant hover:bg-surface-low'
</script>

<template>
  <div
    role="group"
    aria-label="Steuerjahr wählen"
    class="flex w-full items-center justify-between gap-1 rounded-full border border-outline-variant bg-surface-lowest p-1 sm:w-auto"
  >
    <button type="button" aria-label="Vorheriges Jahr" :class="arrow" @click="year--">
      <BaseIcon name="chevron_left" :size="18" />
    </button>
    <button
      v-for="y in years"
      :key="y"
      type="button"
      :aria-pressed="y === year"
      class="min-h-9 rounded-full px-4 text-label text-on-surface-variant tabular-nums hover:bg-surface-low aria-pressed:bg-inverse-surface aria-pressed:px-6 aria-pressed:text-inverse-on-surface"
      @click="year = y"
    >
      {{ y }}
    </button>
    <button type="button" aria-label="Nächstes Jahr" :class="arrow" @click="year++">
      <BaseIcon name="chevron_right" :size="18" />
    </button>
  </div>
</template>
