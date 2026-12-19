<script setup>
import { computed } from 'vue'

// The text with every search word highlighted
const props = defineProps({ text: { type: String, required: true }, query: { type: String, required: true } })
const pieces = computed(() => {
  const words = props.query.split(/\s+/).filter(Boolean).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  return words.length ? props.text.split(new RegExp(`(${words.join('|')})`, 'gi')) : [props.text]
})
</script>

<template>
  <template v-for="(piece, i) in pieces" :key="i">
    <mark v-if="i % 2" class="rounded-sm bg-highlight text-on-highlight">{{ piece }}</mark>
    <template v-else>{{ piece }}</template>
  </template>
</template>
