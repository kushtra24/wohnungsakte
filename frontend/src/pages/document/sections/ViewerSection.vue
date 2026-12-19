<script setup>
import { nextTick, ref, useTemplateRef } from 'vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import ViewerPage from '../components/ViewerPage.vue'

const props = defineProps({ pages: { type: Array, required: true } })

const current = ref(0)
const pdfPage = ref(1)
const root = useTemplateRef('root')
const strip = useTemplateRef('strip')

function onScroll() {
  current.value = Math.round(strip.value.scrollLeft / strip.value.clientWidth) || 0 // width 0 while hidden
}

function goTo(n) {
  strip.value.scrollTo({ left: n * strip.value.clientWidth, behavior: 'smooth' })
}

/** Show the page a value was read from (1-based). */
async function show(page) {
  // A single PDF holds all pages; for photos every file is one page.
  if (props.pages.length === 1 && props.pages[0].pdf) pdfPage.value = page
  else goTo(Math.min(page, props.pages.length) - 1)
  await nextTick()
  root.value.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}
defineExpose({ show })

const arrow =
  'flex size-11 items-center justify-center rounded-full text-on-surface-variant hover:bg-surface-low disabled:opacity-30'
</script>

<template>
  <section ref="root" aria-label="Dokument" class="min-w-0 scroll-mt-32">
    <BaseCard class="flex flex-col gap-2 p-4">
      <div class="relative">
        <div
          ref="strip"
          class="flex h-96 snap-x snap-mandatory overflow-x-auto rounded-lg border border-outline-variant bg-surface-low [scrollbar-width:none] lg:h-[calc(100dvh-14.5rem)] lg:min-h-96"
          @scroll.passive="onScroll"
        >
          <div v-for="(page, n) in pages" :key="page.url" class="relative h-full w-full shrink-0 snap-center">
            <ViewerPage :page="page" :number="n + 1" :pdf-page="pdfPage" />
          </div>
        </div>
        <span
          v-if="pages.length > 1"
          class="pointer-events-none absolute right-2 bottom-2 rounded-full bg-inverse-surface px-2 py-1 text-label-sm text-inverse-on-surface tabular-nums"
        >
          Seite {{ current + 1 }} / {{ pages.length }}
        </span>
      </div>
      <div v-if="pages.length > 1" class="flex items-center justify-between">
        <button type="button" aria-label="Vorherige Seite" :class="arrow" :disabled="current === 0" @click="goTo(current - 1)">
          <BaseIcon name="chevron_left" />
        </button>
        <div v-if="pages.length <= 10" class="flex gap-1" aria-hidden="true">
          <span
            v-for="(page, n) in pages"
            :key="page.url"
            class="size-2.5 rounded-full"
            :class="n === current ? 'bg-primary' : 'bg-outline-variant'"
          />
        </div>
        <button
          type="button"
          aria-label="Nächste Seite"
          :class="arrow"
          :disabled="current === pages.length - 1"
          @click="goTo(current + 1)"
        >
          <BaseIcon name="chevron_right" />
        </button>
      </div>
    </BaseCard>
  </section>
</template>
