<script setup>
import { computed } from 'vue'
import BaseCard from '@/components/base/BaseCard.vue'
import { formatDateTime, formatPercent } from '@/utils/format'

const props = defineProps({ run: { type: Object, required: true } })
const mistakes = computed(() => props.run.confusions.reduce((sum, c) => sum + c.count, 0))
</script>

<template>
  <BaseCard as="li" class="flex min-w-0 flex-col gap-2 p-4">
    <p class="text-label-sm wrap-anywhere text-on-surface-variant tabular-nums">
      {{ run.when ? formatDateTime(run.when) : run.file }} · {{ run.model }}
    </p>
    <p class="flex items-baseline gap-2">
      <span class="font-display text-display tabular-nums">{{ run.accuracy === null ? '–' : formatPercent(run.accuracy) }}</span>
      <span class="text-body text-on-surface-variant">richtig erkannt</span>
    </p>
    <p class="text-body text-on-surface-variant tabular-nums">
      {{ run.documents }} Dokumente · {{ run.false_retakes }} zu Unrecht als unscharf gemeldet
    </p>
    <details v-if="mistakes" class="text-body">
      <summary class="flex min-h-11 cursor-pointer items-center text-label text-primary">
        {{ mistakes }} {{ mistakes === 1 ? 'Verwechslung' : 'Verwechslungen' }} ansehen
      </summary>
      <ul class="flex flex-col gap-2">
        <li v-for="c in run.confusions" :key="`${c.expected}-${c.predicted}`">
          {{ c.count }}× <strong>{{ c.expected }}</strong> als <strong>{{ c.predicted }}</strong> erkannt
        </li>
      </ul>
    </details>
  </BaseCard>
</template>
