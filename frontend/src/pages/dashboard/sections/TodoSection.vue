<script setup>
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { useShowMore } from '@/composables/useShowMore'
import TodoCard from '../components/TodoCard.vue'

const props = defineProps({ documents: { type: Array, required: true } })
const { visible, hidden, showAll } = useShowMore(() => props.documents, 4)
</script>

<template>
  <BaseCard as="section" class="flex flex-col gap-4 p-4 sm:p-6">
    <BaseSectionHeading title="Zu erledigen">
      <template #icon><BaseIcon name="pending_actions" :size="22" class="text-warning" /></template>
      <BaseBadge v-if="documents.length" tone="warning">
        {{ documents.length }} {{ documents.length === 1 ? 'offene Aufgabe' : 'offene Aufgaben' }}
      </BaseBadge>
    </BaseSectionHeading>
    <div v-if="documents.length" class="grid gap-4 md:grid-cols-2">
      <TodoCard v-for="d in visible" :key="d.id" :document="d" />
    </div>
    <p v-else class="flex items-center gap-2 text-body text-on-surface-variant">
      <BaseIcon name="check_circle" class="text-success" />Alles erledigt. Neue Belege erscheinen hier zum Prüfen.
    </p>
    <BaseButton v-if="hidden" variant="ghost" class="self-center" @click="showAll = true">
      {{ hidden }} weitere anzeigen
    </BaseButton>
  </BaseCard>
</template>
