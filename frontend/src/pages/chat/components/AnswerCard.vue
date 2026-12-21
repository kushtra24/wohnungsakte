<script setup>
import { computed } from 'vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { formatDateTime } from '@/utils/format'
import { splitAnswer } from '../answer'
import MarkdownText from '@/components/base/MarkdownText.vue'

const props = defineProps({ message: { type: Object, required: true } })
const answer = computed(() => splitAnswer(props.message.text))

const looks = {
  documents: { icon: 'folder_open', box: 'bg-surface-low', title: 'text-primary' },
  law: { icon: 'gavel', box: 'bg-surface-low', title: 'text-on-surface' },
  meaning: { box: 'bg-success-container/50', title: 'text-on-success-container' },
  check: { box: 'bg-warning-container/40', title: 'text-on-warning-container' },
}
// "In deinen Unterlagen" and "Allgemeine Rechtslage" stand side by side when both are there
const pair = computed(() => ['documents', 'law'].every((k) => answer.value.parts.some((p) => p.kind === k)))
</script>

<template>
  <BaseCard as="article" aria-label="Antwort" class="flex min-w-0 scroll-mt-32 flex-col gap-4 p-4 sm:p-6 lg:scroll-mt-20">
    <MarkdownText v-if="answer.intro" :text="answer.intro" />
    <div v-if="answer.parts.length" class="grid gap-4 md:grid-cols-2">
      <section
        v-for="(part, i) in answer.parts"
        :key="i"
        class="flex min-w-0 flex-col gap-1 rounded-lg p-4"
        :class="[looks[part.kind].box, { 'md:col-span-2': !pair || !looks[part.kind].icon }]"
      >
        <h2 class="flex items-center gap-1 text-label" :class="looks[part.kind].title">
          <BaseIcon v-if="looks[part.kind].icon" :name="looks[part.kind].icon" :size="18" />{{ part.title }}
        </h2>
        <MarkdownText :text="part.text" />
      </section>
    </div>
    <details v-if="answer.sources.length" class="text-body">
      <summary class="flex min-h-11 cursor-pointer items-center text-label text-primary">
        {{ answer.sources.length === 1 ? '1 Quelle' : `${answer.sources.length} Quellen` }} aus dem Web
      </summary>
      <ul class="flex flex-col">
        <li v-for="s in answer.sources" :key="s.url">
          <a :href="s.url" target="_blank" rel="noreferrer" class="inline-flex min-h-9 items-center gap-1 text-primary hover:underline">
            <span class="wrap-anywhere">{{ s.title }}</span><BaseIcon name="open_in_new" :size="14" />
          </a>
        </li>
      </ul>
    </details>
    <p class="border-t border-outline-variant pt-2 text-label-sm wrap-anywhere text-on-surface-variant tabular-nums">
      <template v-if="message.model">Antwort von {{ message.model }} · </template>{{ formatDateTime(message.created) }}
    </p>
  </BaseCard>
</template>
