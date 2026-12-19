<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getDashboard } from '@/api/dashboard'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import PageShell from '@/components/layout/PageShell.vue'
import ChecklistSection from './sections/ChecklistSection.vue'
import DocumentsSection from './sections/DocumentsSection.vue'
import HeadingSection from './sections/HeadingSection.vue'
import TodoSection from './sections/TodoSection.vue'
import UploadSection from './sections/UploadSection.vue'

const route = useRoute()
const router = useRouter()

// The year lives in the address, so reload and the back button keep it.
const year = computed({
  get: () => Number(route.query.year) || new Date().getFullYear(),
  set: (value) => router.push({ query: { year: value } }),
})

const data = ref(null)
const error = ref('')

async function load() {
  const wanted = year.value
  error.value = ''
  try {
    const result = await getDashboard(wanted)
    if (wanted === year.value) data.value = result // ignore answers for a year left meanwhile
  } catch (e) {
    if (wanted !== year.value) return
    data.value = null
    error.value = e.message
  }
}
watch(year, load, { immediate: true })
</script>

<template>
  <PageShell>
    <HeadingSection v-model:year="year" />

    <BaseAlert v-if="error" tone="error">
      <p>{{ error }}</p>
      <BaseButton variant="surface" class="mt-2" @click="load">Nochmal versuchen</BaseButton>
    </BaseAlert>
    <p v-else-if="!data" role="status" class="text-body text-on-surface-variant">Wird geladen …</p>
    <BaseAlert v-else-if="data.profile_missing">
      Kein Profil gefunden. Lege <code>profile.yaml</code> im Datenordner an (Vorlage: <code>profile.example.yaml</code>).
    </BaseAlert>
    <template v-else>
      <div class="grid items-stretch gap-6 lg:grid-cols-12">
        <TodoSection :documents="data.todo" class="lg:col-span-8" />
        <UploadSection :key="year" :year="year" class="lg:col-span-4" />
      </div>
      <div class="grid items-start gap-6 lg:grid-cols-12">
        <ChecklistSection :items="data.items" class="lg:col-span-5" />
        <DocumentsSection :documents="data.documents" class="lg:col-span-7" />
      </div>
    </template>
  </PageShell>
</template>
