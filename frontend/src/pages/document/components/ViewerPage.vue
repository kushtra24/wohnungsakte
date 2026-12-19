<script setup>
import { computed, ref } from 'vue'
import BaseIcon from '@/components/base/BaseIcon.vue'

const props = defineProps({
  page: { type: Object, required: true }, // { url, pdf }
  number: { type: Number, required: true },
  pdfPage: { type: Number, default: 1 },
})
const failed = ref(false)
const pdfUrl = computed(() => `${props.page.url}#page=${props.pdfPage}`)
const openLink = 'absolute inset-0 flex flex-col items-center justify-center gap-2 p-4 text-label text-primary'
</script>

<template>
  <template v-if="page.pdf">
    <!-- phones show PDFs badly inside a page, so they open in the browser's own viewer -->
    <a :href="pdfUrl" target="_blank" :class="openLink" class="lg:hidden">
      <BaseIcon name="description" :size="40" />PDF öffnen<template v-if="pdfPage > 1"> (Seite {{ pdfPage }})</template>
    </a>
    <!-- the key reloads the PDF, a changed #page alone would not move it -->
    <iframe :key="pdfUrl" :src="pdfUrl" :title="`PDF ${number}`" loading="lazy" class="hidden size-full lg:block" />
  </template>
  <a v-else-if="failed" :href="page.url" target="_blank" :class="openLink">
    <BaseIcon name="description" :size="40" />Keine Vorschau, Datei öffnen
  </a>
  <a v-else :href="page.url" target="_blank" :aria-label="`Seite ${number} groß anzeigen`" class="block size-full">
    <img :src="page.url" :alt="`Seite ${number}`" loading="lazy" class="size-full object-contain" @error="failed = true" />
  </a>
</template>
