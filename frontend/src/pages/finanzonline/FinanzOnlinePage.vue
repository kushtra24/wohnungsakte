<script setup>
import { computed, ref, watch } from 'vue'
import * as api from '@/api/finanzonline'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import ProfileMissing from '@/components/layout/ProfileMissing.vue'
import { useYearData } from '@/composables/useYearData'
import StepCard from './components/StepCard.vue'

const { year, data, error, load } = useYearData(api.getSteps)
const done = computed(() => data.value?.steps.filter((s) => s.done).length ?? 0)
const saveError = ref('')
const busy = ref(false)
watch(year, () => (saveError.value = ''))

async function tick(id, value) {
  busy.value = true
  saveError.value = ''
  const shown = year.value
  try {
    const result = await api.tickStep(shown, id, value)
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
    <section class="flex min-w-0 flex-col gap-1">
      <p class="text-body text-on-surface-variant">Einkommensteuererklärung Schritt für Schritt</p>
      <h1 class="font-display text-display lg:text-display-lg">FinanzOnline {{ year }}</h1>
      <p v-if="data?.steps.length" class="text-body text-on-surface-variant">
        {{ done }} von {{ data.steps.length }} erledigt. Die Werte kommen von den Seiten E1 und E1b, Kopieren übernimmt sie
        so, wie FinanzOnline sie erwartet.
      </p>
    </section>
    <BaseAlert v-if="saveError" tone="error">{{ saveError }}</BaseAlert>
    <BaseLoadState v-if="!data" :error="error" @retry="load" />
    <ProfileMissing v-else-if="data.profile_missing" />
    <BaseAlert v-else-if="!data.available">Für {{ data.year }} hat die App die Formulare noch nicht.</BaseAlert>
    <ol v-else class="flex max-w-3xl flex-col gap-4">
      <StepCard
        v-for="(step, i) in data.steps"
        :key="step.id"
        :step="step"
        :number="i + 1"
        :busy="busy"
        @tick="(value) => tick(step.id, value)"
      />
    </ol>
  </PageShell>
</template>
