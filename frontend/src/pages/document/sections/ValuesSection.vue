<script setup>
import { computed, ref, watch } from 'vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import ValueField from '../components/ValueField.vue'

const props = defineProps({ document: { type: Object, required: true }, busy: { type: String, required: true } })
defineEmits(['save', 'show-page'])

const saved = computed(() => Object.fromEntries(props.document.fields.map((f) => [f.name, f.value])))
const values = ref({ ...saved.value })
// Start over only when the saved values change, so saving the tax year keeps unsaved input here.
watch(() => JSON.stringify(saved.value), () => (values.value = { ...saved.value }))

const inReview = computed(() => props.document.fields_status === 'review')
const changed = computed(() => props.document.fields.some((f) => values.value[f.name] !== f.value))
</script>

<template>
  <BaseCard as="form" class="flex flex-col gap-4 p-4 sm:p-6" @submit.prevent="$emit('save', values)">
    <BaseSectionHeading title="Ausgelesene Werte">
      <BaseBadge v-if="!inReview" tone="success">bestätigt</BaseBadge>
    </BaseSectionHeading>
    <p class="text-body text-on-surface-variant">
      <template v-if="inReview">
        Vergleiche jeden Wert mit dem Zitat. Leer lassen, wenn es ihn im Dokument nicht gibt.
      </template>
      <template v-else>Ein Wert ist falsch? Hier ändern, die App rechnet sofort damit.</template>
    </p>

    <div class="flex flex-col divide-y divide-outline-variant">
      <ValueField
        v-for="field in document.fields"
        :key="field.name"
        v-model="values[field.name]"
        :field="field"
        class="py-4 first:pt-0 last:pb-0"
        @show-page="$emit('show-page', $event)"
      />
    </div>

    <BaseButton
      type="submit"
      :loading="busy === 'values'"
      :disabled="!!busy || (!inReview && !changed)"
    >
      {{ inReview ? 'Werte bestätigen' : 'Änderungen speichern' }}
    </BaseButton>
    <RouterLink
      v-if="document.can_book && !inReview"
      :to="{ name: 'bookings' }"
      class="inline-flex min-h-11 items-center justify-center text-label text-primary hover:underline"
    >
      Zu Einnahmen &amp; Ausgaben
    </RouterLink>
  </BaseCard>
</template>
