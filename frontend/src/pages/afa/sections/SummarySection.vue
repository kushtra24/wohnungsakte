<script setup>
import { formatEur, formatPercent } from '@/utils/format'
import SummaryFigure from '../components/SummaryFigure.vue'

defineProps({ result: { type: Object, required: true }, year: { type: Number, required: true } })
</script>

<template>
  <section aria-label="Ergebnis" class="flex flex-col gap-4 rounded-xl bg-primary-container p-6 text-on-primary-container">
    <div>
      <p class="text-label-sm text-inverse-primary">
        AfA-Bemessungsgrundlage ({{ formatPercent(result.building_share) }} Gebäudeanteil)
      </p>
      <p class="mt-1 font-display text-display tabular-nums lg:text-display-lg">{{ formatEur(result.building) }}</p>
    </div>
    <div class="grid grid-cols-2 gap-2 border-t border-inverse-primary/20 pt-2">
      <SummaryFigure
        :label="Number(result.rate) ? `AfA ${year} (${formatPercent(result.rate, 1)})` : `AfA ${year}`"
        :value="formatEur(result.amount)"
      />
      <SummaryFigure :label="`Grundanteil (${formatPercent(result.land_share)})`" :value="formatEur(result.land)" />
    </div>
    <p v-if="year < result.first_year" class="text-body text-inverse-primary">
      Die AfA beginnt mit der Vermietung {{ result.first_year }}.
    </p>
  </section>
</template>
