<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { renderMarkdown } from '@/utils/markdown'

const props = defineProps({ text: { type: String, required: true } })
const base = import.meta.env.BASE_URL
const html = computed(() => renderMarkdown(props.text, base))
const router = useRouter()

// links into the app without reloading it
function follow(event) {
  const href = event.target.closest('a')?.getAttribute('href')
  if (!href?.startsWith(base) || event.ctrlKey || event.metaKey || event.shiftKey) return
  event.preventDefault()
  router.push(href.slice(base.length - 1))
}
</script>

<template>
  <!-- v-html is safe here: renderMarkdown escapes HTML and allows only harmless links -->
  <div class="markdown min-w-0 text-body wrap-break-word" @click="follow" v-html="html" />
</template>

<style scoped>
.markdown :deep(> * + *),
.markdown :deep(li + li) {
  margin-top: 8px;
}
.markdown :deep(ul) {
  list-style: disc;
  padding-left: 20px;
}
.markdown :deep(ol) {
  list-style: decimal;
  padding-left: 20px;
}
.markdown :deep(:is(h1, h2, h3, h4, h5, h6, strong, th)) {
  font-weight: 600;
}
.markdown :deep(a) {
  color: var(--color-primary);
  text-decoration: underline;
  overflow-wrap: anywhere;
}
.markdown :deep(:is(table, pre)) {
  display: block;
  overflow-x: auto;
}
.markdown :deep(:is(th, td)) {
  border-bottom: 1px solid var(--color-outline-variant);
  padding: 4px 12px 4px 0;
  text-align: left;
  vertical-align: top;
}
.markdown :deep(blockquote) {
  border-left: 2px solid var(--color-outline-variant);
  padding-left: 12px;
}
</style>
