<script setup>
import { computed, ref } from 'vue'
import { getBanks, importPayments, previewExport } from '@/api/bank'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseFilePicker from '@/components/base/BaseFilePicker.vue'
import BaseModal from '@/components/base/BaseModal.vue'
import BaseSelectField from '@/components/base/BaseSelectField.vue'
import { useShowMore } from '@/composables/useShowMore'
import PaymentRow from './PaymentRow.vue'

const props = defineProps({ year: { type: Number, required: true }, categories: { type: Array, required: true } })
const emit = defineEmits(['saved', 'close'])

const banks = ref([])
const bank = ref('n26')
const payments = ref(null) // null = no file yet; { ...Payment, category, reserve } as edited here
const otherYears = ref(0)
const busy = ref('')
const error = ref('')

async function run(name, action) {
  busy.value = name
  error.value = ''
  try {
    await action()
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = ''
  }
}
run('banks', async () => (banks.value = await getBanks()))

// TODO(bank): all banks except N26 are placeholders, see BANKS in wohnungsakte/bank.py
const bankOptions = computed(() =>
  banks.value.map((b) => ({ value: b.id, label: b.ready ? b.label : `${b.label} (kommt später)`, disabled: !b.ready })),
)

const read = ([file]) =>
  file &&
  run('read', async () => {
    const result = await previewExport(bank.value, file, props.year)
    otherYears.value = result.other_years
    // probably entered by hand already: the user has to choose it on purpose
    payments.value = result.payments
      .filter((p) => !p.imported)
      .map((p) => ({ ...p, category: p.by_hand ? '' : p.category, reserve: p.reserve.replace('.', ',') }))
    done.value = result.payments.length - payments.value.length
    suggested.value = new Set(payments.value.filter((p) => p.category || p.by_hand).map((p) => p.source))
    all.value = suggested.value.size === 0
  })

const done = ref(0) // imported earlier
const suggested = ref(new Set()) // fixed after reading, so a row does not vanish while it is edited
const all = ref(false)
const query = ref('')
const matches = computed(() => {
  const q = query.value.trim().toLowerCase()
  return payments.value.filter((p) =>
    q ? `${p.partner} ${p.reference} ${p.amount.replace('.', ',')}`.toLowerCase().includes(q) : all.value || suggested.value.has(p.source) || p.category,
  )
})
const { visible, hidden, showAll } = useShowMore(() => (payments.value ? matches.value : []), 50)
const chosen = computed(() => payments.value?.filter((p) => p.category) ?? [])

const options = [{ value: '', label: 'Nicht übernehmen' }, ...props.categories.map((c) => ({ value: c.id, label: c.label }))]
const save = () =>
  run('save', async () => {
    const result = await importPayments(
      props.year,
      chosen.value.map((p) => ({ ...p, reserve: p.category === 'betriebskosten' ? p.reserve : '' })),
    )
    emit('saved', result)
    emit('close')
  })
</script>

<template>
  <BaseModal :title="`Kontoauszug ${year} importieren`" :unsaved="chosen.length > 0" @close="$emit('close')">
    <template v-if="!payments">
      <BaseSelectField v-model="bank" label="Deine Bank" :options="bankOptions" />
      <ol class="flex list-decimal flex-col gap-1 pl-5 text-body">
        <li>N26 im Browser öffnen (in der App gibt es nur PDF).</li>
        <li>Bei den Downloads des Kontos den Zeitraum 1.1. bis 31.12.{{ year }} und CSV wählen.</li>
        <li>Die Datei hier auswählen.</li>
      </ol>
      <p class="text-body text-on-surface-variant">
        Die Datei wird nur auf deinem Computer gelesen, keine KI sieht sie. Gespeichert wird nur, was du auswählst.
      </p>
      <BaseAlert v-if="error" tone="error"><span class="wrap-anywhere">{{ error }}</span></BaseAlert>
      <BaseFilePicker accept=".csv,text/csv" icon="upload_file" variant="primary" :loading="busy === 'read'" :disabled="!!busy" @pick="read">
        CSV-Datei auswählen
      </BaseFilePicker>
    </template>
    <template v-else>
      <p class="text-body text-on-surface-variant">
        Wähle bei jeder Zahlung der Wohnung, was sie ist. Alles andere bleibt draußen.
        <template v-if="done">{{ done }} schon importiert.</template>
        <template v-if="otherYears">{{ otherYears }} aus anderen Jahren, dafür oben das Jahr wechseln.</template>
      </p>
      <BaseAlert v-if="!payments.length">In der Datei ist nichts Neues für {{ year }}.</BaseAlert>
      <template v-else>
        <div class="flex flex-wrap items-center gap-2">
          <input
            v-model="query"
            type="search"
            aria-label="Zahlungen durchsuchen"
            placeholder="Name, Text oder Betrag"
            class="min-h-11 min-w-0 flex-1 rounded-full border border-outline-variant bg-surface-low px-4 text-base"
          />
          <BaseButton variant="outline" :aria-pressed="all" @click="all = !all">
            {{ all ? 'Nur Vorschläge' : `Alle ${payments.length} zeigen` }}
          </BaseButton>
        </div>
        <ul class="flex flex-col divide-y divide-outline-variant">
          <PaymentRow
            v-for="p in visible"
            :key="p.source"
            v-model:category="p.category"
            v-model:reserve="p.reserve"
            :payment="p"
            :options="options"
          />
        </ul>
        <p v-if="!visible.length" class="text-body text-on-surface-variant">Nichts gefunden.</p>
        <BaseButton v-if="hidden" variant="ghost" class="self-center" @click="showAll = true">{{ hidden }} weitere anzeigen</BaseButton>
      </template>
      <div class="sticky bottom-0 -mx-4 -mb-4 flex flex-col gap-2 border-t border-outline-variant bg-surface-lowest p-4 sm:-mx-6 sm:-mb-6 sm:px-6">
        <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
        <BaseButton :loading="busy === 'save'" :disabled="!!busy || !chosen.length" @click="save">
          {{ chosen.length === 1 ? '1 Zahlung übernehmen' : `${chosen.length} Zahlungen übernehmen` }}
        </BaseButton>
      </div>
    </template>
  </BaseModal>
</template>
