<script setup>
import { computed } from 'vue'
import { documentUrl } from '@/api/documents'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { documentStates, documentTitle } from '../documentStates'

const props = defineProps({ document: { type: Object, required: true } })
const state = computed(() => documentStates[props.document.state])
</script>

<template>
  <a
    :href="documentUrl(document.id)"
    class="flex items-center justify-between gap-2 rounded-lg p-4 transition-colors duration-100"
    :class="state.card"
  >
    <span class="min-w-0">
      <span class="block text-label-sm" :class="state.accent">{{ state.task }}</span>
      <span class="line-clamp-2 text-title wrap-break-word hyphens-auto">{{ documentTitle(document) }}</span>
      <span class="line-clamp-2 text-body wrap-break-word text-on-surface-variant">{{ state.detail(document) }}</span>
    </span>
    <BaseIcon :name="state.icon" :class="state.accent" />
  </a>
</template>
