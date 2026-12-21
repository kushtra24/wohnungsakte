<script setup>
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import AnswerField from '../components/AnswerField.vue'
import ComputedField from '../components/ComputedField.vue'

defineProps({
  title: { type: String, required: true },
  fields: { type: Array, required: true },
  values: { type: Object, required: true },
  errors: { type: Object, required: true },
})
defineEmits(['change'])
</script>

<template>
  <BaseCard as="section" class="flex flex-col gap-4 p-4 sm:p-6">
    <BaseSectionHeading :title="title" />
    <p v-if="fields.some((f) => f.helper)" class="text-body text-on-surface-variant">
      Hilfe der App, steht so nicht im Formular. Die Ergebnisse erscheinen nach dem Speichern.
    </p>
    <template v-for="field in fields" :key="field.key">
      <ComputedField v-if="field.readonly" :field="field" />
      <AnswerField
        v-else
        :field="field"
        :model-value="values[field.key]"
        :error="errors[field.key]"
        @update:model-value="$emit('change', field.key, $event)"
      />
    </template>
  </BaseCard>
</template>
