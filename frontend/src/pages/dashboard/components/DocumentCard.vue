<script setup>
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { thumbUrl } from '@/api/documents'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { documentStates, documentTitle } from '@/utils/documentStates'

const props = defineProps({ document: { type: Object, required: true } })
const state = computed(() => documentStates[props.document.state])
const thumbFailed = ref(false)
const details = computed(() => {
  const { id, year, files } = props.document
  return [`#${id}`, year, files > 1 && `${files} Seiten`].filter(Boolean).join(' · ')
})
</script>

<template>
  <BaseCard
    :as="RouterLink"
    :to="{ name: 'document', params: { id: document.id } }"
    class="flex items-center gap-4 p-4 transition-colors duration-100 hover:bg-surface-low"
  >
    <img
      v-if="document.has_thumb && !thumbFailed"
      :src="thumbUrl(document.id)"
      alt=""
      loading="lazy"
      class="h-18 w-14 shrink-0 rounded-md border border-outline-variant object-cover"
      @error="thumbFailed = true"
    />
    <span
      v-else
      class="flex h-18 w-14 shrink-0 items-center justify-center rounded-md border border-outline-variant bg-surface-low text-outline"
    >
      <BaseIcon name="description" :size="24" />
    </span>
    <span class="flex min-w-0 flex-1 flex-col gap-1">
      <span class="line-clamp-2 text-title wrap-break-word hyphens-auto">{{ documentTitle(document) }}</span>
      <span class="text-body text-on-surface-variant tabular-nums">{{ details }}</span>
      <BaseBadge :tone="state.tone">{{ state.badge }}</BaseBadge>
    </span>
  </BaseCard>
</template>
