<script setup>
import { computed, ref } from 'vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { documentStates } from '@/utils/documentStates'

const props = defineProps({ message: { type: Object, required: true } })
const isLong = computed(() => props.message.text.length > 800) // e.g. a pasted e-mail
const open = ref(false)
</script>

<template>
  <div
    data-question
    class="flex max-w-[90%] scroll-mt-32 flex-col items-start gap-1 self-end rounded-xl rounded-br-sm bg-inverse-surface px-4 py-3 text-inverse-on-surface sm:max-w-[75%] lg:scroll-mt-20 lg:px-6 lg:py-4"
  >
    <p v-if="message.text" class="text-base wrap-anywhere whitespace-pre-wrap" :class="{ 'line-clamp-8': isLong && !open }">
      {{ message.text }}
    </p>
    <button v-if="isLong" type="button" class="min-h-11 text-label-sm text-inverse-primary underline" @click="open = !open">
      {{ open ? 'Weniger anzeigen' : 'Ganz anzeigen' }}
    </button>
    <div v-if="message.file" class="flex max-w-full flex-col text-label-sm text-inverse-primary">
      <component
        :is="message.file.url ? 'a' : 'span'"
        :href="message.file.url"
        :target="message.file.url && '_blank'"
        class="flex min-h-9 items-center gap-1 [a]:underline"
      >
        <BaseIcon name="attach_file" :size="16" /><span class="wrap-anywhere">{{ message.file.name }}</span>
      </component>
      <RouterLink
        v-if="message.document"
        :to="{ name: 'document', params: { id: message.document.id } }"
        class="flex min-h-9 items-center gap-1 underline"
      >
        <BaseIcon name="description" :size="16" />
        Dokument #{{ message.document.id }}: {{ documentStates[message.document.state]?.badge }}
      </RouterLink>
      <details v-if="message.file.text">
        <summary class="flex min-h-9 cursor-pointer items-center underline">Gelesenen Text anzeigen</summary>
        <p class="max-h-80 overflow-y-auto text-body wrap-anywhere whitespace-pre-wrap text-inverse-on-surface">
          {{ message.file.text }}
        </p>
      </details>
    </div>
  </div>
</template>
