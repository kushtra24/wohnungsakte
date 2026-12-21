<script setup>
import { computed, reactive, watch } from 'vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import BaseSelectField from '@/components/base/BaseSelectField.vue'

const props = defineProps({ data: { type: Object, required: true }, busy: { type: String, default: '' } })
const emit = defineEmits(['save'])
const keys = ['miete.art', 'miete.hauptmietzins', 'miete.basis', 'miete.klausel']
const form = reactive({})
const reset = () => keys.forEach((k) => (form[k] = (props.data.settings[k] ?? '').replace('.', k === 'miete.hauptmietzins' ? ',' : '.')))
watch(() => props.data.settings, reset, { immediate: true })

const kinds = computed(() => [{ value: '', label: '—' }, ...props.data.kinds.map((k) => ({ value: k.id, label: k.label }))])
const why = computed(() => props.data.kinds.find((k) => k.id === form['miete.art'])?.why ?? '')
const clause = [{ value: '', label: '—' }, { value: 'ja', label: 'ja' }, { value: 'nein', label: 'nein' }]
</script>

<template>
  <section class="flex min-w-0 flex-col gap-2">
    <BaseSectionHeading title="Deine Wohnung und dein Vertrag" />
    <BaseCard as="form" class="flex flex-col gap-4 p-4" @submit.prevent="emit('save', { ...form })">
      <BaseSelectField v-model="form['miete.art']" label="Was für eine Wohnung?" :options="kinds" :hint="why" />
      <BaseSelectField
        v-model="form['miete.klausel']"
        label="Steht im Mietvertrag eine Wertsicherung (Index)?"
        :options="clause"
        hint="Ohne sie darf die Miete nicht erhöht werden."
      />
      <p v-if="data.settings.clause" class="rounded-md bg-surface-low p-3 text-body wrap-break-word">
        Aus deinem Mietvertrag: „{{ data.settings.clause }}“
      </p>
      <div class="grid gap-4 sm:grid-cols-2">
        <BaseInput
          v-model="form['miete.hauptmietzins']"
          label="Hauptmietzins jetzt, pro Monat"
          inputmode="decimal"
          placeholder="0,00"
          hint="Ohne Betriebskosten und ohne USt."
        />
        <BaseInput
          v-model="form['miete.basis']"
          label="Ausgangsmonat (MM.JJJJ)"
          placeholder="10.2024"
          hint="Monat des Vertragsabschlusses. Wurde schon erhöht: der Indexmonat der letzten Erhöhung."
        />
      </div>
      <BaseButton type="submit" class="self-start" :loading="busy === 'save'" :disabled="!!busy">Speichern</BaseButton>
    </BaseCard>
  </section>
</template>
