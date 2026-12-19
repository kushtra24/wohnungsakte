<script setup>
import { ref, watch } from 'vue'
import { searchChat } from '@/api/chat'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { formatDay } from '@/utils/format'
import HistoryLink from '../components/HistoryLink.vue'
import MarkedText from '../components/MarkedText.vue'

defineProps({
  conversations: { type: Array, required: true },
  current: { type: Number, default: null },
})

const query = ref('')
const hits = ref(null) // null = not searching
const error = ref('')
watch(query, (q, _, onCleanup) => {
  error.value = ''
  if (!q.trim()) return (hits.value = null)
  let stale = false
  const timer = setTimeout(async () => {
    try {
      const found = await searchChat(q)
      if (!stale) hits.value = found
    } catch (e) {
      if (!stale) error.value = e.message
    }
  }, 250)
  onCleanup(() => {
    stale = true
    clearTimeout(timer)
  })
})
</script>

<template>
  <BaseCard as="aside" aria-label="Gespräche" class="min-w-0 flex-col gap-4 p-4">
    <RouterLink
      :to="{ name: 'chat' }"
      class="flex min-h-11 shrink-0 items-center justify-center gap-1 rounded-full bg-inverse-surface px-4 text-label text-inverse-on-surface"
    >
      <BaseIcon name="add" :size="18" />Neues Gespräch
    </RouterLink>
    <label class="relative flex shrink-0 items-center">
      <BaseIcon name="search" :size="18" class="pointer-events-none absolute left-3 text-on-surface-variant" />
      <input
        v-model="query"
        type="search"
        aria-label="Gespräche durchsuchen"
        placeholder="Fragen und Antworten suchen"
        class="min-h-11 w-full min-w-0 rounded-full border border-outline-variant bg-surface-low pr-4 pl-10 text-base"
      />
    </label>
    <nav aria-label="Verlauf" class="flex min-h-0 flex-col gap-1 lg:overflow-y-auto">
      <p role="status" class="px-2 text-label-sm text-on-surface-variant">
        <template v-if="error">{{ error }}</template>
        <template v-else-if="hits">
          {{ hits.length === 1 ? '1 Treffer' : `${hits.length} Treffer` }}{{ hits.length === 50 ? ' (nur die neuesten)' : '' }}
        </template>
        <template v-else>{{ conversations.length ? 'Verlauf' : 'Noch keine Gespräche' }}</template>
      </p>
      <template v-if="hits">
        <HistoryLink
          v-for="h in hits"
          :key="h.id"
          :to="{ name: 'chat', params: { id: h.conversation_id }, hash: `#m${h.id}` }"
          :meta="`${h.role === 'user' ? 'Du' : 'Antwort'} · ${formatDay(h.created)}`"
        >
          <MarkedText :text="h.title" :query="query" />
          <template #detail><MarkedText :text="h.snippet" :query="query" /></template>
        </HistoryLink>
      </template>
      <template v-else>
        <HistoryLink
          v-for="c in conversations"
          :key="c.id"
          :to="{ name: 'chat', params: { id: c.id } }"
          :current="c.id === current"
          :meta="`${formatDay(c.last)} · ${c.messages === 1 ? '1 Nachricht' : `${c.messages} Nachrichten`}`"
        >
          {{ c.title }}
        </HistoryLink>
      </template>
    </nav>
  </BaseCard>
</template>
