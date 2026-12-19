<script setup>
import { computed, ref, watch } from 'vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import BaseSelectField from '@/components/base/BaseSelectField.vue'

const props = defineProps({ document: { type: Object, required: true }, busy: { type: String, required: true } })
const emit = defineEmits(['confirm', 'change-year', 'read-values'])

const itemId = ref(props.document.item_id)
const year = ref(props.document.year)
watch(() => props.document.year, (y) => (year.value = y))
watch(() => props.document.item_id, (id) => (itemId.value = id))

const inReview = computed(() => props.document.state === 'type')
const options = computed(() => props.document.options.map((o) => ({ value: o.id, label: o.title })))
const yearChanged = computed(() => year.value !== props.document.year)

function submit() {
  if (inReview.value) emit('confirm', itemId.value, year.value)
  else if (yearChanged.value) emit('change-year', year.value)
}
</script>

<template>
  <BaseCard as="form" class="flex flex-col gap-4 p-4 sm:p-6" @submit.prevent="submit">
    <template v-if="inReview">
      <div class="flex items-start gap-2 rounded-md bg-surface-low p-2">
        <BaseIcon name="wand_stars" class="mt-0.5 text-primary" />
        <div class="flex min-w-0 flex-col gap-1">
          <span class="text-label-sm text-primary">KI-Vorschlag: {{ document.type ?? 'keiner' }}</span>
          <p class="text-body text-pretty wrap-break-word text-on-surface-variant">{{ document.note }}</p>
        </div>
      </div>
      <BaseSelectField v-model="itemId" label="Dokumenttyp" :options="options" />
    </template>
    <div v-else-if="document.type" class="flex flex-col gap-1">
      <span class="text-label">Dokumenttyp</span>
      <p class="text-base">{{ document.type }}</p>
    </div>

    <BaseInput
      v-model="year"
      label="Steuerjahr"
      type="number"
      min="2000"
      max="2100"
      required
      class="tabular-nums"
    />
    <p class="text-label-sm text-on-surface-variant">
      Bei jährlichen Unterlagen (z.B. Lohnzettel) das Jahr, für das sie gelten.
    </p>

    <BaseButton v-if="inReview" type="submit" :loading="busy === 'type'" :disabled="!!busy">
      {{ busy === 'type' ? 'Wird gespeichert …' : 'Bestätigen' }}
    </BaseButton>
    <BaseButton v-else-if="yearChanged" type="submit" :loading="busy === 'year'" :disabled="!!busy">
      Steuerjahr speichern
    </BaseButton>
    <BaseButton
      v-if="document.can_read_values"
      variant="outline"
      :loading="busy === 'read'"
      :disabled="!!busy"
      @click="$emit('read-values')"
    >
      {{ busy === 'read' ? 'Wird gelesen …' : 'Werte auslesen' }}
    </BaseButton>
  </BaseCard>
</template>
