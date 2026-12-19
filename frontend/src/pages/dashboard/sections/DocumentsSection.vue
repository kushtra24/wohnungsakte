<script setup>
import BaseButton from '@/components/base/BaseButton.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { useShowMore } from '@/composables/useShowMore'
import DocumentCard from '../components/DocumentCard.vue'

const props = defineProps({ documents: { type: Array, required: true } })
const { visible, hidden, showAll } = useShowMore(() => props.documents, 8)
</script>

<template>
  <section class="flex flex-col gap-2">
    <BaseSectionHeading title="Alle Dokumente">
      <span class="text-label-sm text-on-surface-variant">
        {{ documents.length }} {{ documents.length === 1 ? 'Beleg' : 'Belege' }}, alle Jahre
      </span>
    </BaseSectionHeading>
    <div v-if="documents.length" class="grid gap-4 md:grid-cols-2">
      <DocumentCard v-for="d in visible" :key="d.id" :document="d" />
    </div>
    <p v-else class="text-body text-on-surface-variant">Noch keine Belege. Lade oben den ersten hoch.</p>
    <BaseButton v-if="hidden" variant="ghost" class="self-center" @click="showAll = true">
      {{ hidden }} weitere anzeigen
    </BaseButton>
  </section>
</template>
