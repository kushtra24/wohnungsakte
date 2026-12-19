<script setup>
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { formatEur } from '@/utils/format'
import CostRow from '../components/CostRow.vue'

defineProps({ result: { type: Object, required: true } })
</script>

<template>
  <BaseCard as="section" class="flex flex-col gap-2 p-4 sm:p-6">
    <BaseSectionHeading title="Anschaffungskosten" />
    <ul class="divide-y divide-outline-variant">
      <CostRow v-for="row in result.costs" :key="row.label" :row="row" />
    </ul>
    <p class="flex items-center justify-between gap-4 border-t border-outline-variant pt-2 text-title">
      <span>Summe Anschaffungskosten</span>
      <span class="shrink-0 text-primary tabular-nums">{{ formatEur(result.total) }}</span>
    </p>
  </BaseCard>
</template>
