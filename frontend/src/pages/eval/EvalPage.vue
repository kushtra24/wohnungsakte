<script setup>
import { nextTick, ref, watch } from 'vue'
import { fetchSuggestions, getEval, saveLabels } from '@/api/eval'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import BaseSaveBar from '@/components/base/BaseSaveBar.vue'
import PageShell from '@/components/layout/PageShell.vue'
import { useUnsavedWarning } from '@/composables/useUnsavedWarning'
import HeadingSection from './sections/HeadingSection.vue'
import PhotosSection from './sections/PhotosSection.vue'
import RunsSection from './sections/RunsSection.vue'
import SuggestSection from './sections/SuggestSection.vue'
import { useLabels } from './useLabels'

const data = ref(null)
const loadError = ref('')
const { photos, changes, counts, set, acceptAll, payload, snapshot, settle } = useLabels(data)
useUnsavedWarning(() => changes.value > 0)

async function load() {
  loadError.value = ''
  try {
    data.value = await getEval()
  } catch (e) {
    loadError.value = e.message
  }
}
load()

const saving = ref(false)
const saved = ref(false)
const saveError = ref('')
watch(changes, (n) => n && (saved.value = false))

async function save() {
  if (saving.value) return
  saving.value = true
  saveError.value = ''
  const sent = snapshot()
  try {
    data.value = await saveLabels(payload())
    settle(sent)
    await nextTick()
    saved.value = changes.value === 0
  } catch (e) {
    saveError.value = e.message
  } finally {
    saving.value = false
  }
}

const suggesting = ref(false)
const suggestError = ref('')
const suggestResult = ref(null) // { suggested, failed }

async function suggest() {
  suggesting.value = true
  suggestError.value = ''
  suggestResult.value = null
  try {
    const { suggested, failed, ...result } = await fetchSuggestions()
    data.value = result
    suggestResult.value = { suggested, failed }
  } catch (e) {
    suggestError.value = e.message
  } finally {
    suggesting.value = false
  }
}
</script>

<template>
  <PageShell>
    <HeadingSection :counts="counts" />
    <BaseLoadState v-if="!data" :error="loadError" @retry="load" />
    <template v-else>
      <BaseAlert v-if="!photos.length">
        Keine Fotos gefunden. Kopiere sie nach <code class="wrap-anywhere">{{ data.photos_path }}</code> und lade die
        Seite neu.
      </BaseAlert>
      <template v-else>
        <SuggestSection
          :counts="counts"
          :unsaved="changes > 0"
          :busy="suggesting"
          :error="suggestError"
          :result="suggestResult"
          @suggest="suggest"
          @accept-all="acceptAll"
        />
        <form class="flex flex-col gap-6" @submit.prevent="save">
          <PhotosSection
            :photos="photos"
            :counts="counts"
            :options="data.options"
            :ignore="data.ignore"
            :reload-key="data"
            @change="set"
          />
          <BaseSaveBar :changes="changes" :saving="saving" :saved="saved" :error="saveError" />
        </form>
      </template>
      <RunsSection :runs="data.runs" :can-run="data.photos.some((p) => p.type && !p.suggested && p.type !== data.ignore)" />
    </template>
  </PageShell>
</template>
