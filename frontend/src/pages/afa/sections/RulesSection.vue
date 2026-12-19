<script setup>
import BaseIcon from '@/components/base/BaseIcon.vue'

defineProps({ rules: { type: Array, required: true } }) // [{ title, why, source }]
const site = (url) => new URL(url).hostname.replace(/^www\./, '')
</script>

<template>
  <section
    aria-label="Regeln"
    class="flex flex-col gap-4 rounded-xl border border-outline-variant bg-surface-low p-4 text-on-surface-variant"
  >
    <div v-for="rule in rules" :key="rule.title" class="flex flex-col gap-1">
      <h2 class="text-label-sm">{{ rule.title }}</h2>
      <p class="text-body text-pretty">{{ rule.why }}</p>
      <a
        :href="rule.source"
        target="_blank"
        rel="noreferrer"
        class="inline-flex w-fit items-center gap-1 py-1 text-label-sm text-primary hover:underline"
      >
        Quelle: {{ site(rule.source) }}<BaseIcon name="open_in_new" :size="14" />
      </a>
    </div>
  </section>
</template>
