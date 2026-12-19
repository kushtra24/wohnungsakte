<script setup>
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { formatDate, formatEur } from '@/utils/format'

defineProps({ bookings: { type: Array, required: true }, categories: { type: Object, required: true } })
defineEmits(['open'])
</script>

<template>
  <section class="flex min-w-0 flex-col gap-2">
    <BaseSectionHeading title="Einträge">
      <BaseBadge>{{ bookings.length }}</BaseBadge>
    </BaseSectionHeading>
    <BaseCard v-if="bookings.length" as="ul" class="divide-y divide-outline-variant overflow-hidden">
      <li v-for="b in bookings" :key="b.id" class="flex items-stretch">
        <button type="button" class="flex min-w-0 flex-1 items-center gap-2 p-4 text-left hover:bg-surface-low" @click="$emit('open', b)">
          <span class="flex min-w-0 flex-1 flex-col">
            <span class="text-title">{{ categories[b.category].label }}</span>
            <span v-if="b.text" class="text-body wrap-anywhere">{{ b.text }}</span>
            <span class="text-body text-on-surface-variant tabular-nums">
              {{ formatDate(b.date) }}<template v-if="categories[b.category].group === 'none'"> · zählt nicht mit</template>
            </span>
          </span>
          <span class="shrink-0 text-title tabular-nums" :class="{ 'text-success': categories[b.category].group === 'income' }">
            {{ formatEur(b.amount) }}
          </span>
        </button>
        <RouterLink
          v-if="b.document_id"
          :to="{ name: 'document', params: { id: b.document_id } }"
          :aria-label="`Beleg, Dokument #${b.document_id}`"
          class="flex w-12 shrink-0 items-center justify-center border-l border-outline-variant text-primary hover:bg-surface-low"
        >
          <BaseIcon name="description" />
        </RouterLink>
      </li>
    </BaseCard>
    <p v-else class="text-body text-pretty text-on-surface-variant">
      Noch nichts eingetragen. Fang mit der Miete an: Gleiche Beträge kannst du für mehrere Monate auf einmal eintragen.
    </p>
  </section>
</template>
