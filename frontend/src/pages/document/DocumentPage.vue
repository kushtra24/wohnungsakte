<script setup>
import { computed, ref, useTemplateRef, watch } from 'vue'
import * as api from '@/api/documents'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import DocumentTitle from './components/DocumentTitle.vue'
import RejectSection from './sections/RejectSection.vue'
import StatusSection from './sections/StatusSection.vue'
import TypeSection from './sections/TypeSection.vue'
import ValuesSection from './sections/ValuesSection.vue'
import ViewerSection from './sections/ViewerSection.vue'

const props = defineProps({ id: { type: Number, required: true } })

const doc = ref(null)
const loadError = ref('')
const actionError = ref('')
const busy = ref('') // name of the running action
const viewer = useTemplateRef('viewer')

async function load() {
  const { id } = props
  doc.value = null
  loadError.value = ''
  actionError.value = ''
  try {
    const result = await api.getDocument(id)
    if (id === props.id) doc.value = result
  } catch (e) {
    if (id === props.id) loadError.value = e.message
  }
}
watch(() => props.id, load, { immediate: true })

/** Runs one action at a time; its answer is the updated document. */
async function run(name, action) {
  if (busy.value) return
  const { id } = props
  busy.value = name
  actionError.value = ''
  try {
    const result = await action(id)
    if (id === props.id) doc.value = result
  } catch (e) {
    if (id === props.id) actionError.value = e.message
  } finally {
    busy.value = ''
  }
}

const canReject = computed(() => !['processing', 'rejected'].includes(doc.value.state))
const showValues = computed(
  () => doc.value.fields.length > 0 && doc.value.fields_status !== 'error' && doc.value.state !== 'rejected',
)
</script>

<template>
  <PageShell>
    <template #header><DocumentTitle :id="id" :document="doc" /></template>
    <DocumentTitle :id="id" :document="doc" class="hidden lg:flex" />

    <BaseLoadState v-if="!doc" :error="loadError" @retry="load" />
    <div v-else class="grid items-start gap-6 lg:grid-cols-12">
      <ViewerSection ref="viewer" :key="id" :pages="doc.pages" class="lg:sticky lg:top-20 lg:col-span-7" />
      <div class="flex min-w-0 flex-col gap-6 lg:col-span-5">
        <StatusSection
          :document="doc"
          :busy="busy"
          @retry="run('retry', api.retryDocument)"
          @reload="load"
        />
        <TypeSection
          :key="id"
          :document="doc"
          :busy="busy"
          @confirm="(itemId, year) => run('type', (id) => api.confirmType(id, itemId, year))"
          @change-year="(year) => run('year', (id) => api.changeYear(id, year))"
          @read-values="run('read', api.readValues)"
        />
        <ValuesSection
          v-if="showValues"
          :key="id"
          :document="doc"
          :busy="busy"
          @save="(values) => run('values', (id) => api.saveValues(id, values))"
          @show-page="viewer.show($event)"
        />
        <RejectSection v-if="canReject" :busy="busy" @reject="run('reject', api.rejectDocument)" />
      </div>
    </div>

    <!-- always in view, the button that failed can be anywhere on the page -->
    <BaseAlert
      v-if="actionError"
      tone="error"
      class="fixed inset-x-4 bottom-6 z-30 mx-auto max-w-md shadow-lg"
    >
      <div class="flex items-center justify-between gap-2">
        <span class="min-w-0 wrap-break-word">{{ actionError }}</span>
        <BaseButton variant="surface" @click="actionError = ''">OK</BaseButton>
      </div>
    </BaseAlert>
  </PageShell>
</template>
