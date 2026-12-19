<script setup>
import { computed } from 'vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { documentStates, documentTitle } from '@/utils/documentStates'

const props = defineProps({
  id: { type: Number, required: true },
  document: { type: Object, default: null }, // null while loading
})

const state = computed(() => documentStates[props.document?.state])
const title = computed(() => (props.document ? documentTitle(props.document) : `Dokument #${props.id}`))
const details = computed(() => {
  const { files, year } = props.document
  return `#${props.id} · ${files} ${files === 1 ? 'Datei' : 'Dateien'} · ${year}`
})

// Back to the AfA page if the user came from there, otherwise to the dashboard.
const previous = window.history.state?.back ?? ''
const back = { name: previous.startsWith('/afa') ? 'afa' : 'dashboard' }
</script>

<template>
  <div class="flex min-w-0 items-center gap-2 lg:gap-4">
    <RouterLink
      :to="back"
      aria-label="Zurück"
      class="flex size-11 shrink-0 items-center justify-center rounded-full bg-surface-low hover:bg-surface-container"
    >
      <BaseIcon name="arrow_back" />
    </RouterLink>
    <div class="min-w-0 flex-1">
      <h1 class="truncate text-title lg:font-display lg:text-display lg:font-normal lg:overflow-visible lg:whitespace-normal">{{ title }}</h1>
      <p v-if="document" class="truncate text-label-sm text-on-surface-variant tabular-nums">{{ details }}</p>
    </div>
    <BaseBadge v-if="document" :tone="state.tone">{{ state.badge }}</BaseBadge>
  </div>
</template>
