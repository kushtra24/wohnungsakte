<script setup>
import BaseAlert from '@/components/base/BaseAlert.vue'

defineProps({ open: { type: Array, required: true }, year: { type: Number, required: true } }) // required fields without a value
defineEmits(['show'])
</script>

<template>
  <BaseAlert :tone="open.length ? 'warning' : 'success'">
    <div class="flex items-center justify-between gap-2">
      <p class="text-title">
        <template v-if="open.length">
          Noch {{ open.length }} {{ open.length === 1 ? 'Pflichtangabe' : 'Pflichtangaben' }} offen
        </template>
        <template v-else>Alle Pflichtangaben sind da</template>
      </p>
      <button
        v-if="open.length"
        type="button"
        class="min-h-11 shrink-0 text-label-sm underline"
        @click="$emit('show', open[0].key)"
      >
        {{ open.length === 1 ? 'Zur Angabe' : 'Zur nächsten' }}
      </button>
    </div>
    <p>Persönliche Angaben gelten für alle Jahre und beide Formulare, jährliche nur für {{ year }}.</p>
  </BaseAlert>
</template>
