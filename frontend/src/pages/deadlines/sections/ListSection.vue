<script setup>
import BaseCard from '@/components/base/BaseCard.vue'
import DeadlineRow from '../components/DeadlineRow.vue'
import SavedCheckbox from '@/components/base/SavedCheckbox.vue'

defineProps({
  deadlines: { type: Array, required: true },
  prepayments: { type: Boolean, required: true },
  busy: Boolean,
})
defineEmits(['tick', 'prepayments'])
</script>

<template>
  <section class="flex min-w-0 flex-col gap-4">
    <BaseCard as="ul" class="divide-y divide-outline-variant">
      <DeadlineRow
        v-for="d in deadlines"
        :key="d.id"
        :deadline="d"
        :busy="busy"
        @tick="(done) => $emit('tick', d.id, done)"
      />
    </BaseCard>
    <label class="flex min-h-11 items-start gap-2 text-body">
      <SavedCheckbox :checked="prepayments" :disabled="busy" @change="$emit('prepayments', $event)" />
      <span>
        Ich zahle Einkommensteuer voraus
        <span class="block text-on-surface-variant">
          Nur ankreuzen, wenn dir das Finanzamt einen Vorauszahlungsbescheid geschickt hat. Das kommt oft erst nach der
          ersten Erklärung.
        </span>
      </span>
    </label>
  </section>
</template>
