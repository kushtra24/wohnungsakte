<script setup>
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import { formatEur } from '@/utils/format'

defineProps({ data: { type: Object, required: true }, busy: { type: String, default: '' } })
defineEmits(['applied'])
</script>

<template>
  <section class="flex min-w-0 flex-col gap-2">
    <BaseAlert v-if="!data.result">{{ data.problem }}</BaseAlert>
    <BaseCard v-else class="flex flex-col gap-3 p-4">
      <p class="text-body text-on-surface-variant">Höchstens erlaubt ab 1. April {{ data.year }}</p>
      <p class="font-display text-display tabular-nums">{{ formatEur(data.result.new) }}</p>
      <p class="text-title tabular-nums">
        statt {{ formatEur(data.result.rent) }}, das sind {{ formatEur(data.result.difference) }} mehr im Monat
      </p>
      <ul class="flex flex-col gap-1 text-body">
        <li v-for="y in data.result.years" :key="y.year">
          {{ y.year }}: Preise +{{ y.change }} %, davon zählen {{ y.counted }} %<template v-if="y.months < 12">,
            für {{ y.months }} von 12 Monaten</template>
        </li>
      </ul>
      <ul class="flex list-disc flex-col gap-1 pl-5 text-body text-on-surface-variant">
        <li>Nur der Hauptmietzins steigt, nicht die Betriebskosten.</li>
        <li>Erlaubt dein Vertrag weniger (z.B. erst ab einem Schwellenwert), gilt der kleinere Betrag.</li>
        <li>Teil deinem Mieter die neue Miete schriftlich mit, mit dieser Berechnung.</li>
      </ul>
      <BaseButton variant="outline" class="self-start" :loading="busy === 'applied'" :disabled="!!busy" @click="$emit('applied')">
        So umgesetzt: neue Miete merken
      </BaseButton>
    </BaseCard>
  </section>
</template>
