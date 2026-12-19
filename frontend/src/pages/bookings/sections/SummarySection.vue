<script setup>
import { formatEur } from '@/utils/format'

defineProps({ data: { type: Object, required: true } })
</script>

<template>
  <section class="flex flex-col gap-4 rounded-xl bg-primary-container p-4 text-on-primary-container sm:p-6">
    <dl class="grid gap-4 sm:grid-cols-3">
      <div v-for="[label, value] in [['Einnahmen', data.income], ['Ausgaben', data.costs], ['Bleibt, vor AfA', data.difference]]" :key="label">
        <dt class="text-label-sm text-inverse-primary">{{ label }}</dt>
        <dd class="font-display text-display tabular-nums">{{ formatEur(value) }}</dd>
      </div>
    </dl>
    <p class="text-body text-inverse-primary">
      Rücklage und Kaution sind nicht mitgezählt. Die AfA kommt erst in der E1b dazu.
    </p>
  </section>
</template>
