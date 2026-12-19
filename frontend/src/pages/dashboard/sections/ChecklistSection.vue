<script setup>
import { computed } from 'vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import ChecklistItem from '../components/ChecklistItem.vue'
import SectionHeading from '../components/SectionHeading.vue'

const props = defineProps({ items: { type: Array, required: true } })
const done = computed(() => props.items.filter((i) => i.done).length)
</script>

<template>
  <section class="flex flex-col gap-2">
    <SectionHeading title="Erforderliche Unterlagen">
      <BaseBadge>{{ done }} / {{ items.length }} erledigt</BaseBadge>
    </SectionHeading>
    <BaseCard v-if="items.length" as="ul" class="divide-y divide-outline-variant">
      <ChecklistItem v-for="item in items" :key="item.id" :item="item" />
    </BaseCard>
    <p v-else class="text-body text-on-surface-variant">Für dieses Jahr sind keine Unterlagen nötig.</p>
  </section>
</template>
