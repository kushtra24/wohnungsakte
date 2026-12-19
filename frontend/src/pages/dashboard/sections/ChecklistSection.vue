<script setup>
import { computed, ref } from 'vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import ChecklistItem from '../components/ChecklistItem.vue'
import HelpModal from '../components/HelpModal.vue'

const props = defineProps({ items: { type: Array, required: true } })
const done = computed(() => props.items.filter((i) => i.done).length)
const helpFor = ref(null) // the entry whose help is open
</script>

<template>
  <section class="flex flex-col gap-2">
    <BaseSectionHeading title="Erforderliche Unterlagen">
      <BaseBadge>{{ done }} / {{ items.length }} erledigt</BaseBadge>
    </BaseSectionHeading>
    <BaseCard v-if="items.length" as="ul" class="divide-y divide-outline-variant">
      <ChecklistItem v-for="item in items" :key="item.id" :item="item" @help="helpFor = item" />
    </BaseCard>
    <p v-else class="text-body text-on-surface-variant">Für dieses Jahr sind keine Unterlagen nötig.</p>
    <HelpModal v-if="helpFor" :item="helpFor" @close="helpFor = null" />
  </section>
</template>
