<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import { useUnsavedWarning } from '@/composables/useUnsavedWarning'
import ComposerSection from './sections/ComposerSection.vue'
import HistorySection from './sections/HistorySection.vue'
import ThreadSection from './sections/ThreadSection.vue'
import { useChat } from './useChat'

const props = defineProps({ id: { type: Number, default: null } }) // conversation, null = new one
const route = useRoute()
const { info, conversation, loadError, load, draft, pending, answering, sendError, send, retry } = useChat(() => props.id)
useUnsavedWarning(() => !!draft.text.trim() || !!draft.file)

const showHistory = ref(false) // phone only, always visible on desktop
watch(() => route.fullPath, () => (showHistory.value = false))

const pendingHere = computed(() => (pending.value?.conversationId === props.id ? pending.value : null))
const ready = computed(() => info.value && (props.id === null || conversation.value))

// Start at the found message, otherwise at the last question, so the answer is read from its beginning.
watch([() => conversation.value?.messages.length, pendingHere, () => route.hash, () => props.id], async () => {
  await nextTick()
  if (!conversation.value && !pendingHere.value) return window.scrollTo(0, 0)
  const found = route.hash && !pendingHere.value && document.getElementById(route.hash.slice(1))
  ;(found || [...document.querySelectorAll('[data-question]')].at(-1))?.scrollIntoView({ block: 'start' })
})
</script>

<template>
  <PageShell>
    <div class="grid items-start gap-6 lg:grid-cols-12">
      <div class="flex min-w-0 items-center justify-between gap-2 lg:hidden">
        <h1 class="min-w-0 truncate font-display text-headline">{{ conversation?.title ?? 'Neues Gespräch' }}</h1>
        <BaseButton variant="outline" icon="history" class="shrink-0" :aria-expanded="showHistory" @click="showHistory = !showHistory">
          Verlauf
        </BaseButton>
      </div>
      <HistorySection
        :conversations="info?.conversations ?? []"
        :current="id"
        class="lg:sticky lg:top-20 lg:col-span-4 lg:flex lg:max-h-[calc(100dvh-6.5rem)]"
        :class="showHistory ? 'flex' : 'hidden'"
      />
      <div class="min-w-0 flex-col gap-4 lg:col-span-8 lg:flex" :class="showHistory ? 'hidden' : 'flex'">
        <BaseLoadState v-if="!ready" :error="loadError" @retry="load" />
        <template v-else>
          <h1 class="hidden truncate font-display text-headline lg:block">{{ conversation?.title ?? 'Neues Gespräch' }}</h1>
          <ThreadSection
            :conversation="conversation"
            :pending="pendingHere"
            :answering="answering === id && id !== null"
            :target="route.hash.slice(1)"
            @retry="retry"
          />
          <ComposerSection
            v-model:text="draft.text"
            v-model:file="draft.file"
            v-model:as-document="draft.asDocument"
            v-model:year="draft.year"
            :accept="info.accept"
            :document-types="info.document_types"
            :busy="!!pending || answering !== null"
            :error="sendError"
            :continues="id !== null"
            @send="send"
          />
        </template>
      </div>
    </div>
  </PageShell>
</template>
