<script setup>
import { ref, watch } from 'vue'
import * as api from '@/api/deadlines'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import ProfileMissing from '@/components/layout/ProfileMissing.vue'
import { useYearData } from '@/composables/useYearData'
import CalendarSection from './sections/CalendarSection.vue'
import ListSection from './sections/ListSection.vue'
import YearFolderSection from './sections/YearFolderSection.vue'

const { year, data, error, load } = useYearData(api.getDeadlines)
const saveError = ref('')
const busy = ref(false)
watch(year, () => (saveError.value = ''))

async function save(action) {
  busy.value = true
  saveError.value = ''
  const shown = year.value
  try {
    const result = await action(shown)
    if (shown === year.value) data.value = result
  } catch (e) {
    saveError.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PageShell>
    <section class="min-w-0">
      <p class="text-body text-on-surface-variant">Termine zum Steuerjahr, auch im Jahr danach</p>
      <h1 class="font-display text-display lg:text-display-lg">Fristen {{ year }}</h1>
    </section>
    <BaseAlert v-if="saveError" tone="error">{{ saveError }}</BaseAlert>
    <BaseLoadState v-if="!data" :error="error" @retry="load" />
    <ProfileMissing v-else-if="data.profile_missing" />
    <BaseAlert v-else-if="!data.deadlines.length">{{ year }} war die Wohnung noch nicht vermietet.</BaseAlert>
    <div v-else class="grid items-start gap-6 lg:grid-cols-12">
      <ListSection
        :deadlines="data.deadlines"
        :prepayments="data.prepayments"
        :busy="busy"
        class="lg:col-span-7"
        @tick="(id, done) => save((y) => api.tickDeadline(y, id, done))"
        @prepayments="(on) => save((y) => api.setPrepayments(y, on))"
      />
      <div class="flex min-w-0 flex-col gap-6 lg:col-span-5">
        <CalendarSection :reminders="data.reminders" />
        <YearFolderSection :year="year" :allowed="data.folder_allowed" />
      </div>
    </div>
  </PageShell>
</template>
