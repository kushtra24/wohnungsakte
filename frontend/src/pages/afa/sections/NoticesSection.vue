<script setup>
import BaseAlert from '@/components/base/BaseAlert.vue'

defineProps({
  missing: { type: Array, required: true },
  warnings: { type: Array, required: true },
  priceDocs: { type: Array, required: true }, // ids of all confirmed documents with the purchase price
})
</script>

<template>
  <BaseAlert v-if="missing.length" tone="warning">
    <h2 class="text-title">Das fehlt noch</h2>
    <ul class="mt-1 flex list-disc flex-col gap-1 pl-4">
      <li v-for="text in missing" :key="text">{{ text }}</li>
    </ul>
    <RouterLink :to="{ name: 'dashboard' }" class="mt-1 inline-flex min-h-11 items-center text-label underline">
      Zur Checkliste
    </RouterLink>
  </BaseAlert>
  <BaseAlert v-if="warnings.length" tone="warning">
    <h2 class="text-title">Hinweis prüfen</h2>
    <p v-for="text in warnings" :key="text" class="mt-1 text-pretty">{{ text }}</p>
    <p v-if="priceDocs.length > 1" class="flex flex-wrap items-center gap-x-4">
      Dokumente vergleichen:
      <RouterLink
        v-for="id in priceDocs"
        :key="id"
        :to="{ name: 'document', params: { id } }"
        class="inline-flex min-h-11 items-center text-label underline"
      >
        #{{ id }}
      </RouterLink>
    </p>
  </BaseAlert>
</template>
