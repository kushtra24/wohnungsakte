<script setup>
import { computed } from 'vue'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import AnswerCard from '../components/AnswerCard.vue'
import QuestionBubble from '../components/QuestionBubble.vue'

const props = defineProps({
  conversation: { type: Object, default: null }, // null = new one
  pending: { type: Object, default: null },
  answering: Boolean,
  target: { type: String, default: '' }, // element id of a search hit
})
defineEmits(['retry'])

const messages = computed(() => props.conversation?.messages ?? [])
const waiting = computed(() => !!props.pending || props.answering)
const unanswered = computed(() => !waiting.value && messages.value.at(-1)?.role === 'user')
const mark = (m) => props.target === `m${m.id}` && 'outline-2 outline-offset-2 outline-warning'
</script>

<template>
  <div v-if="!messages.length && !pending" class="flex flex-col gap-2 text-body text-pretty text-on-surface-variant">
    <p>
      Stell eine Frage zu deinen Unterlagen oder zur Rechtslage, z.&nbsp;B. „Kann ich die Miete erhöhen?“. Die Antwort
      trennt, was in deiner Akte steht und was allgemein gilt.
    </p>
    <p>Du kannst auch Notizen, E-Mails und Belege ablegen. Sie werden bei jeder späteren Frage mit durchsucht.</p>
  </div>
  <div v-else class="flex flex-col gap-4">
    <template v-for="m in messages" :key="m.id">
      <QuestionBubble v-if="m.role === 'user'" :id="`m${m.id}`" :message="m" :class="mark(m)" />
      <AnswerCard v-else :id="`m${m.id}`" :message="m" :class="mark(m)" />
    </template>
    <QuestionBubble
      v-if="pending"
      :message="{ text: pending.text, file: pending.fileName ? { name: pending.fileName } : null }"
    />
    <p v-if="waiting" role="status" class="flex items-center gap-2 text-body text-on-surface-variant">
      <BaseIcon name="progress_activity" class="animate-spin" />
      {{ pending?.fileName ? 'Anhang wird gelesen, dann kommt die Antwort' : 'Antwort wird geholt' }} … (bis zu 2 Minuten)
    </p>
    <BaseAlert v-if="unanswered" :tone="conversation.error ? 'error' : 'info'">
      <p>
        <template v-if="conversation.error">
          Deine Nachricht ist gespeichert, aber die Antwort hat nicht geklappt:
          <span class="wrap-anywhere">{{ conversation.error }}</span>
        </template>
        <template v-else>Zur letzten Nachricht gibt es noch keine Antwort.</template>
      </p>
      <BaseButton variant="surface" class="mt-2" @click="$emit('retry')">
        {{ conversation.error ? 'Nochmal versuchen' : 'Antwort holen' }}
      </BaseButton>
    </BaseAlert>
  </div>
</template>
