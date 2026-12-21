<script setup>
import { ref, watch } from 'vue'
import * as api from '@/api/rent'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import { useYearData } from '@/composables/useYearData'
import IndexSection from './sections/IndexSection.vue'
import NewsSection from './sections/NewsSection.vue'
import ResultSection from './sections/ResultSection.vue'
import SettingsSection from './sections/SettingsSection.vue'

const { year, data, error, load } = useYearData(api.getRent)
const busy = ref('') // which action runs
const actionError = ref('')
watch(year, () => (actionError.value = ''))

async function run(name, action) {
  if (busy.value) return
  busy.value = name
  actionError.value = ''
  const shown = year.value
  try {
    const result = await action(shown)
    if (shown === year.value) data.value = result
  } catch (e) {
    actionError.value = e.message
  } finally {
    busy.value = ''
  }
}
</script>

<template>
  <PageShell>
    <section class="flex min-w-0 flex-col gap-1">
      <p class="text-body text-on-surface-variant">Wertsicherung nach dem Mieten-Wertsicherungsgesetz</p>
      <h1 class="font-display text-display lg:text-display-lg">Mieterhöhung {{ year }}</h1>
    </section>
    <BaseAlert v-if="actionError" tone="error">{{ actionError }}</BaseAlert>
    <BaseLoadState v-if="!data" :error="error" @retry="load" />
    <div v-else class="grid items-start gap-6 lg:grid-cols-12">
      <div class="flex min-w-0 flex-col gap-6 lg:col-span-7">
        <ResultSection :data="data" :busy="busy" @applied="run('applied', api.applyRent)" />
        <SettingsSection :data="data" :busy="busy" @save="(v) => run('save', (y) => api.saveRent(y, v))" />
      </div>
      <div class="flex min-w-0 flex-col gap-6 lg:col-span-5">
        <NewsSection :data="data" :busy="busy" @check="run('check', api.checkNews)" />
        <IndexSection :data="data" :busy="busy" @update="run('index', api.updateIndex)" />
      </div>
    </div>
  </PageShell>
</template>
