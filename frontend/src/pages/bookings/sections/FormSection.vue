<script setup>
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { formatEur } from '@/utils/format'

defineProps({ fields: { type: Array, required: true }, source: { type: String, required: true } })
defineEmits(['use'])
const differs = (f) => f.typed !== null && Number(f.typed) !== Number(f.sum)
</script>

<template>
  <section class="flex min-w-0 flex-col gap-2">
    <BaseSectionHeading title="So kommt es in die E1b" />
    <BaseCard as="ul" class="divide-y divide-outline-variant">
      <li v-for="f in fields" :key="f.key" class="flex flex-col gap-1 p-4">
        <div class="flex items-start justify-between gap-2">
          <span class="min-w-0 text-title">{{ f.label }}</span>
          <span class="shrink-0 text-title tabular-nums">{{ formatEur(f.sum) }}</span>
        </div>
        <div class="flex flex-wrap items-center gap-2 text-body text-on-surface-variant">
          <BaseBadge v-if="f.kz">KZ {{ f.kz }}</BaseBadge>
          {{ f.count === 1 ? '1 Eintrag' : `${f.count} Einträge` }}
        </div>
        <div v-if="differs(f)" class="mt-1 flex flex-col items-start gap-2 rounded-lg bg-warning-container p-4 text-body text-on-warning-container">
          <p>
            In der E1b hast du selbst {{ formatEur(f.typed) }} eingetragen. Das gilt, bis du es ersetzt.
          </p>
          <BaseButton variant="surface" @click="$emit('use', f.key)">Durch {{ formatEur(f.sum) }} ersetzen</BaseButton>
        </div>
      </li>
    </BaseCard>
    <div class="flex flex-wrap items-center gap-x-4">
      <RouterLink :to="{ name: 'e1b' }" class="inline-flex min-h-9 items-center text-label text-primary hover:underline">Zur E1b</RouterLink>
      <a :href="source" target="_blank" rel="noreferrer" class="inline-flex min-h-9 items-center text-label-sm text-primary hover:underline">
        Quelle: Formular E1b (BMF)
      </a>
    </div>
  </section>
</template>
