<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { getForm } from '@/api/forms'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import BaseSaveBar from '@/components/base/BaseSaveBar.vue'
import PageShell from '@/components/layout/PageShell.vue'
import ProfileMissing from '@/components/layout/ProfileMissing.vue'
import { useUnsavedWarning } from '@/composables/useUnsavedWarning'
import { useYear } from '@/composables/useYear'
import { useYearData } from '@/composables/useYearData'
import CopySection from './sections/CopySection.vue'
import FieldsSection from './sections/FieldsSection.vue'
import HeadingSection from './sections/HeadingSection.vue'
import PdfSection from './sections/PdfSection.vue'
import ProgressSection from './sections/ProgressSection.vue'
import { useAnswers } from './useAnswers'

const props = defineProps({ form: { type: String, required: true } }) // e1 | e1b

const { setYear, guardYear } = useYear()
const { year, data, error, load } = useYearData((y) => getForm(props.form, y))
const { values, errors, saving, saveError, changed, open, applies, set, save, reset } = useAnswers(data)
watch(() => data.value?.year, reset)

const sections = computed(() =>
  data.value.sections
    .map((s) => ({ ...s, fields: s.fields.filter(applies) }))
    .filter((s) => s.fields.length),
)

function show(key) {
  const el = document.getElementById(`f-${key}`)
  el?.scrollIntoView({ block: 'center' })
  el?.focus({ preventScroll: true })
}

const justSaved = ref(false)
watch(() => changed.value.length, (n) => n && (justSaved.value = false))

async function submit() {
  await save()
  const [firstError] = Object.keys(errors.value)
  justSaved.value = !saveError.value && !firstError
  await nextTick()
  if (firstError) show(firstError)
}

guardYear(useUnsavedWarning(() => changed.value.length > 0))
onBeforeUnmount(() => guardYear(null))
</script>

<template>
  <PageShell>
    <HeadingSection :year="year" :form="form" :data="data" />
    <BaseLoadState v-if="!data" :error="error" @retry="load" />
    <ProfileMissing v-else-if="data.profile_missing" />
    <BaseAlert v-else-if="!data.available">
      <p>Für {{ data.year }} gibt es dieses Formular hier noch nicht.</p>
      <div class="mt-2 flex flex-wrap gap-2">
        <BaseButton v-for="y in data.years" :key="y" variant="surface" @click="setYear(y)">Zu {{ y }} wechseln</BaseButton>
      </div>
    </BaseAlert>
    <div v-else class="grid items-start gap-6 lg:grid-cols-12">
      <form class="flex min-w-0 flex-col gap-6 lg:col-span-7" novalidate @submit.prevent="submit">
        <ProgressSection :open="open" :year="data.year" @show="show" />
        <FieldsSection
          v-for="section in sections"
          :key="section.title"
          :title="section.title"
          :fields="section.fields"
          :values="values"
          :errors="errors"
          @change="set"
        />
        <BaseSaveBar :changes="changed.length" :saving="saving" :saved="justSaved" :error="saveError" />
      </form>
      <div class="flex min-w-0 flex-col gap-6 lg:col-span-5">
        <PdfSection :data="data" :unsaved="changed.length > 0" :open-count="open.length" />
        <CopySection :sections="data.sections" />
      </div>
    </div>
  </PageShell>
</template>
