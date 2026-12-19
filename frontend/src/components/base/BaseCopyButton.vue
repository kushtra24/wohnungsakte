<script setup>
import { ref } from 'vue'
import { copyText } from '@/utils/copy'

const props = defineProps({
  text: { type: String, required: true },
  label: { type: String, required: true }, // what is copied, for screen readers
})
const status = ref('Kopieren')
let timer

async function copy() {
  status.value = (await copyText(props.text)) ? 'Kopiert' : 'Geht nicht'
  clearTimeout(timer)
  timer = setTimeout(() => (status.value = 'Kopieren'), 2000)
}
</script>

<template>
  <button
    type="button"
    class="min-h-11 min-w-22 shrink-0 rounded-full bg-surface-low px-4 text-label-sm text-primary hover:bg-surface-container"
    :aria-label="`${label} kopieren`"
    @click="copy"
  >
    <span aria-live="polite">{{ status }}</span>
  </button>
</template>
