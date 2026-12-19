<script setup>
import { computed } from 'vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'

const props = defineProps({ item: { type: Object, required: true } })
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
  </li>
</template>
