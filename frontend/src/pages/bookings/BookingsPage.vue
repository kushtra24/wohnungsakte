<script setup>
import { computed, ref, watch } from 'vue'
import * as api from '@/api/bookings'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import { useYearData } from '@/composables/useYearData'
import BankImportModal from './components/BankImportModal.vue'
import BookingModal from './components/BookingModal.vue'
import FormSection from './sections/FormSection.vue'
import HeadingSection from './sections/HeadingSection.vue'
import ListSection from './sections/ListSection.vue'
import SuggestionsSection from './sections/SuggestionsSection.vue'
import SummarySection from './sections/SummarySection.vue'

const { year, data, error, load } = useYearData(api.getBookings)
const categories = computed(() => Object.fromEntries(data.value.categories.map((c) => [c.id, c])))

const editing = ref(null) // the entry in the modal, new ones have no id
const importing = ref(false)
const actionError = ref('')
watch(year, () => (actionError.value = ''))

const create = (given = {}) =>
  (editing.value = { date: '', category: 'miete', amount: '', text: '', year: null, document_id: null, ...given })

async function useSum(key) {
  actionError.value = ''
  try {
    data.value = await api.useSum(year.value, key)
  } catch (e) {
    actionError.value = e.message
  }
}

const monthName = (m) => new Date(2000, m - 1).toLocaleDateString('de-AT', { month: 'long' })
</script>

<template>
  <PageShell>
    <HeadingSection :year="year" :can-add="!!data" @add="create()" @import="importing = true" />
    <BaseLoadState v-if="!data" :error="error" @retry="load" />
    <template v-else>
      <SummarySection :data="data" />
      <BaseAlert v-if="data.rent_gaps.length" tone="warning">
        Keine Miete eingetragen für {{ data.rent_gaps.map(monthName).join(', ') }}. Fehlt ein Eintrag, oder stand die
        Wohnung leer?
      </BaseAlert>
      <BaseAlert v-if="actionError" tone="error">{{ actionError }}</BaseAlert>
      <div class="grid items-start gap-6 lg:grid-cols-12">
        <ListSection :bookings="data.bookings" :categories="categories" class="lg:col-span-7" @open="editing = $event" />
        <div class="order-first flex min-w-0 flex-col gap-6 lg:order-none lg:col-span-5">
          <SuggestionsSection
            v-if="data.suggestions.length"
            :suggestions="data.suggestions"
            :categories="categories"
            @pick="({ title, ...receipt }) => create(receipt)"
          />
          <FormSection v-if="data.fields.length" :fields="data.fields" :source="data.source" @use="useSum" />
        </div>
      </div>
      <BankImportModal
        v-if="importing"
        :year="year"
        :categories="data.categories"
        @saved="data = $event"
        @close="importing = false"
      />
      <BookingModal
        v-if="editing"
        :booking="editing"
        :categories="data.categories"
        :shown-year="year"
        @saved="data = $event"
        @close="editing = null"
      />
    </template>
  </PageShell>
</template>
