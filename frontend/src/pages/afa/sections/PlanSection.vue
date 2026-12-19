<script setup>
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { formatEur, formatPercent } from '@/utils/format'

const props = defineProps({ plan: { type: Array, required: true }, year: { type: Number, required: true } })
const isCurrent = (row) => row.first <= props.year && props.year <= row.last
</script>

<template>
  <section class="flex flex-col gap-2">
    <BaseSectionHeading title="Abschreibungsplan" />
    <BaseCard class="overflow-x-auto">
      <table class="w-full text-left text-body tabular-nums">
        <thead class="border-b border-outline-variant bg-surface-low text-label-sm text-on-surface-variant">
          <tr>
            <th scope="col" class="px-4 py-2">Jahr</th>
            <th scope="col" class="px-4 py-2">Satz</th>
            <th scope="col" class="px-4 py-2 text-right">AfA pro Jahr</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-outline-variant">
          <tr
            v-for="row in plan"
            :key="row.first"
            :class="{ 'bg-surface-low text-title text-primary': isCurrent(row) }"
            :aria-current="isCurrent(row) || undefined"
          >
            <td class="px-4 py-2">{{ row.first === row.last ? row.first : `${row.first}–${row.last}` }}</td>
            <td class="px-4 py-2">{{ formatPercent(row.rate, 1) }}</td>
            <td class="px-4 py-2 text-right">{{ formatEur(row.amount) }}</td>
          </tr>
        </tbody>
      </table>
    </BaseCard>
  </section>
</template>
