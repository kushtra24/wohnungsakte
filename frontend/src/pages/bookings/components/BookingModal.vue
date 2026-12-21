<script setup>
import { computed, reactive, ref, watch } from 'vue'
import * as api from '@/api/bookings'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import BaseModal from '@/components/base/BaseModal.vue'
import BaseSelectField from '@/components/base/BaseSelectField.vue'

const props = defineProps({
  booking: { type: Object, required: true }, // without id: a new one
  categories: { type: Array, required: true },
  shownYear: { type: Number, required: true }, // the page's year, its list comes back after saving
})
const emit = defineEmits(['saved', 'close'])

const form = reactive({ ...props.booking, amount: props.booking.amount.replace('.', ','), months: props.booking.months ?? 1 })
const groups = { income: 'Einnahme', cost: 'Ausgabe', none: 'Nur merken' }
const options = props.categories.map((c) => ({ value: c.id, label: `${groups[c.group]}: ${c.label}` }))
const why = computed(() => props.categories.find((c) => c.id === form.category)?.why)

// Around New Year a payment can belong to the other year, otherwise the year follows from the date.
const paidYear = computed(() => Number(form.date.slice(0, 4)) || null)
const otherYear = computed(() => ({ '01': paidYear.value - 1, 12: paidYear.value + 1 })[form.date.slice(5, 7)])
const years = computed(() => [paidYear.value, otherYear.value].map((y) => ({ value: y, label: String(y) })))
const canChooseYear = computed(() => !!paidYear.value && !!otherYear.value && form.months === 1)
watch(paidYear, (y) => (form.year = y))
watch(() => form.date, () => {
  if (form.year !== paidYear.value && form.year !== otherYear.value) form.year = paidYear.value
})

const months = Array.from({ length: 12 }, (_, i) => ({ value: i + 1, label: i ? `${i + 1} Monate hintereinander` : 'Einmal' }))

const busy = ref('')
const error = ref('')
async function run(name, action) {
  if (busy.value) return
  busy.value = name
  error.value = ''
  try {
    emit('saved', await action())
    emit('close')
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = ''
  }
}
function save() {
  const { id, ...values } = form
  const body = { ...values, year: canChooseYear.value ? form.year : paidYear.value }
  run('save', () => (id ? api.changeBooking(props.shownYear, id, body) : api.addBooking(props.shownYear, body)))
}
const confirming = ref(false)
</script>

<template>
  <BaseModal :title="booking.id ? 'Eintrag ändern' : 'Neuer Eintrag'" @close="$emit('close')">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <BaseSelectField v-model="form.category" label="Was ist es?" :options="options" :hint="why" />
      <div class="grid gap-4 sm:grid-cols-2">
        <BaseInput v-model="form.amount" label="Betrag in €" required inputmode="decimal" placeholder="0,00" autocomplete="off" hint="Geld zurückbekommen? Mit Minus." />
        <BaseInput v-model="form.date" type="date" label="Bezahlt am" required hint="Tag der Zahlung, nicht der Rechnung." />
      </div>
      <BaseSelectField
        v-if="canChooseYear"
        v-model="form.year"
        label="Zählt für das Steuerjahr"
        :options="years"
        hint="Regelmäßige Zahlungen rund um den Jahreswechsel können zum anderen Jahr gehören, bitte prüfen."
      />
      <BaseSelectField v-if="!booking.id && (!booking.document_id || booking.months > 1)" v-model="form.months" label="Wie oft?" :options="months" />
      <BaseInput v-model="form.text" label="Notiz" maxlength="300" autocomplete="off" />
      <p v-if="booking.document_id" class="text-body text-on-surface-variant">Beleg: Dokument #{{ booking.document_id }}</p>
      <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
      <div class="flex flex-wrap justify-end gap-2">
        <template v-if="booking.id">
          <BaseButton v-if="!confirming" variant="ghost" class="mr-auto" @click="confirming = true">Löschen</BaseButton>
          <BaseButton
            v-else
            variant="danger"
            class="mr-auto"
            :loading="busy === 'delete'"
            @click="run('delete', () => api.deleteBooking(shownYear, booking.id))"
          >
            Wirklich löschen
          </BaseButton>
        </template>
        <BaseButton type="submit" :loading="busy === 'save'" :disabled="!!busy">Speichern</BaseButton>
      </div>
    </form>
  </BaseModal>
</template>
