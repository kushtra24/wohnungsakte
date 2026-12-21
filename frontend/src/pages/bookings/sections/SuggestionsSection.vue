<script setup>
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { formatDate, formatEur } from '@/utils/format'

defineProps({ suggestions: { type: Array, required: true }, categories: { type: Object, required: true } })
defineEmits(['pick'])
</script>

<template>
  <section class="flex min-w-0 flex-col gap-2">
    <BaseSectionHeading title="Aus deinen Belegen" />
    <p class="text-body text-on-surface-variant">Schon bezahlt? Dann eintragen und das Zahlungsdatum prüfen.</p>
    <BaseCard as="ul" class="divide-y divide-outline-variant">
      <li v-for="s in suggestions" :key="`${s.document_id}-${s.date}`" class="flex items-center justify-between gap-2 p-4">
        <div class="flex min-w-0 flex-col">
          <span class="text-title tabular-nums">
            {{ formatEur(s.amount) }}<template v-if="s.months > 1"> × {{ s.months }}</template> · {{ categories[s.category].label }}
          </span>
          <span v-if="s.date" class="text-body text-on-surface-variant">
            {{ s.months > 1 ? `${s.months} Monate` : '1 Monat' }} ab {{ formatDate(s.date) }}
          </span>
          <span v-if="s.text" class="text-body wrap-anywhere text-on-surface-variant">{{ s.text }}</span>
          <RouterLink :to="{ name: 'document', params: { id: s.document_id } }" class="w-fit py-1 text-label-sm text-primary hover:underline">
            Dokument #{{ s.document_id }}
          </RouterLink>
        </div>
        <BaseButton variant="outline" class="shrink-0" :aria-label="`Dokument #${s.document_id} eintragen${s.date ? ` ab ${formatDate(s.date)}` : ''}`" @click="$emit('pick', s)">
          Eintragen
        </BaseButton>
      </li>
    </BaseCard>
  </section>
</template>
