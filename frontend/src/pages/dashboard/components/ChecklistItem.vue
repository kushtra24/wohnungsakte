<script setup>
import { computed } from 'vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'

const props = defineProps({ item: { type: Object, required: true } })
defineEmits(['help'])
// the two tax forms have their own page
const form = computed(() => ({ formular_e1: 'E1', beilage_e1b: 'E1b' })[props.item.id])
const sourceName = computed(() => new URL(props.item.source).hostname.replace(/^www\./, ''))
</script>

<template>
  <li class="flex items-start gap-2 p-4">
    <BaseIcon
      :name="item.done ? 'check_circle' : 'radio_button_unchecked'"
      :size="22"
      class="mt-0.5"
      :class="item.done ? 'text-success' : 'text-outline'"
    />
    <div class="flex min-w-0 flex-1 flex-col gap-1">
      <div class="flex flex-wrap items-center gap-1">
        <h3 class="text-title">{{ item.title }}</h3>
        <span class="sr-only">{{ item.done ? '(erledigt)' : '(fehlt)' }}</span>
        <BaseBadge v-if="item.kind === 'permanent'">einmalig</BaseBadge>
        <BaseBadge v-if="item.optional">falls zutreffend</BaseBadge>
      </div>
      <p class="text-body text-on-surface-variant">{{ item.why }}</p>
      <a :href="item.source" target="_blank" rel="noreferrer" class="w-fit text-label-sm text-primary hover:underline">
        Quelle: {{ sourceName }}
      </a>
    </div>
    <RouterLink
      v-if="form"
      :to="{ name: form.toLowerCase() }"
      class="-my-2 flex size-11 shrink-0 items-center justify-center rounded-full text-primary hover:bg-surface-low"
      :aria-label="`${form} ausfüllen`"
      :title="`${form} ausfüllen`"
    >
      <BaseIcon name="edit_document" :size="22" />
    </RouterLink>
    <button
      type="button"
      class="-my-2 -mr-2 flex size-11 shrink-0 items-center justify-center rounded-full text-primary hover:bg-surface-low"
      :aria-label="`Hilfe: ${item.title}`"
      aria-haspopup="dialog"
      @click="$emit('help')"
    >
      <BaseIcon name="help" :size="22" />
    </button>
  </li>
</template>
