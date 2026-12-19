<script setup>
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import BaseSelect from '@/components/base/BaseSelect.vue'
import { formatDate, formatEur } from '@/utils/format'

defineProps({ payment: { type: Object, required: true }, options: { type: Array, required: true } })
const category = defineModel('category', { type: String, required: true })
const reserve = defineModel('reserve', { type: String, required: true })
</script>

<template>
  <li class="flex flex-col gap-2 py-4">
    <div class="flex items-start justify-between gap-2">
      <div class="flex min-w-0 flex-col">
        <span class="text-title wrap-anywhere">{{ payment.partner || 'Ohne Namen' }}</span>
        <span v-if="payment.reference" class="text-body wrap-anywhere">{{ payment.reference }}</span>
        <span class="text-body text-on-surface-variant tabular-nums">{{ formatDate(payment.date) }}</span>
      </div>
      <span class="shrink-0 text-title tabular-nums" :class="{ 'text-success': !payment.amount.startsWith('-') }">
        {{ formatEur(payment.amount) }}
      </span>
    </div>
    <BaseBadge v-if="payment.by_hand" tone="warning">Vielleicht schon von Hand eingetragen</BaseBadge>
    <BaseSelect v-model="category" :label="`Was ist die Zahlung von ${payment.partner} am ${formatDate(payment.date)}?`" :options="options" />
    <BaseInput
      v-if="category === 'betriebskosten' && payment.amount.startsWith('-')"
      v-model="reserve"
      label="Davon Rücklage in €"
      inputmode="decimal"
      placeholder="0,00"
      autocomplete="off"
      hint="Steht auf der Vorschreibung der Hausverwaltung. Dieser Teil zählt nicht als Ausgabe."
    />
  </li>
</template>
