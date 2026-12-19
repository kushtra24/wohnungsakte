<script setup>
import { formatEur } from '@/utils/format'

defineProps({ row: { type: Object, required: true } }) // { label, amount, sources }
</script>

<template>
  <li class="flex items-center justify-between gap-4 py-2">
    <div class="min-w-0">
      <p class="text-body">{{ row.label }}</p>
      <p v-if="row.sources.length" class="flex flex-wrap gap-x-4">
        <RouterLink
          v-for="source in row.sources"
          :key="source.id"
          :to="{ name: 'document', params: { id: source.id } }"
          class="py-1 text-label-sm text-primary hover:underline"
        >
          {{ source.label }}
        </RouterLink>
      </p>
    </div>
    <span class="shrink-0 text-title tabular-nums">{{ formatEur(row.amount) }}</span>
  </li>
</template>
