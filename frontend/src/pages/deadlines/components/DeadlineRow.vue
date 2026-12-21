<script setup>
import { computed } from 'vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { daysText } from '@/utils/deadlines'
import { formatDate } from '@/utils/format'
import SavedCheckbox from '@/components/base/SavedCheckbox.vue'

const props = defineProps({ deadline: { type: Object, required: true }, busy: Boolean })
defineEmits(['tick'])

const badge = computed(() => {
  const { state, days } = props.deadline
  if (state === 'done') return { tone: 'success', text: 'erledigt' }
  if (state === 'past') return { tone: 'neutral', text: 'vorbei' }
  return { tone: { overdue: 'error', soon: 'warning' }[state] ?? 'neutral', text: days > 365 ? '' : daysText(days) }
})
const sourceName = computed(() => new URL(props.deadline.source).hostname.replace(/^www\./, ''))
</script>

<template>
  <li class="flex items-start gap-2 p-4">
    <SavedCheckbox
      v-if="deadline.todo"
      :aria-label="`Erledigt: ${deadline.title}`"
      :checked="deadline.state === 'done'"
      :disabled="busy || deadline.by_document"
      @change="$emit('tick', $event)"
    />
    <BaseIcon v-else name="event" class="mt-0.5 text-outline" />
    <div class="flex min-w-0 flex-1 flex-col gap-1">
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-title tabular-nums">{{ formatDate(deadline.date) }}</span>
        <BaseBadge v-if="badge.text" :tone="badge.tone">{{ badge.text }}</BaseBadge>
      </div>
      <p class="text-title wrap-break-word" :class="{ 'text-on-surface-variant': ['done', 'past'].includes(deadline.state) }">
        {{ deadline.title }}
      </p>
      <p class="text-body text-on-surface-variant">
        {{ deadline.why }}<template v-if="deadline.by_document"> Das Dokument ist schon in der Akte.</template>
      </p>
      <a :href="deadline.source" target="_blank" rel="noreferrer" class="w-fit py-1 text-label-sm text-primary hover:underline">
        Quelle: {{ sourceName }}
      </a>
    </div>
  </li>
</template>
