<script setup>
import { computed } from 'vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import CopyRow from '@/components/base/CopyRow.vue'

const props = defineProps({ sections: { type: Array, required: true } })
const fields = computed(() => props.sections.flatMap((s) => s.fields).filter((f) => f.applies && f.shown && !f.helper))
</script>

<template>
  <section class="flex flex-col gap-2">
    <BaseSectionHeading title="Für FinanzOnline kopieren" />
    <p class="text-body text-on-surface-variant">
      Gespeicherte Werte. In FinanzOnline heißen die Felder gleich, Beträge kommen zur Kennzahl (KZ).
    </p>
    <BaseCard v-if="fields.length" as="ul" class="divide-y divide-outline-variant">
      <CopyRow v-for="field in fields" :key="field.key" :field="field" />
    </BaseCard>
    <p v-else class="text-body text-on-surface-variant">Noch nichts gespeichert.</p>
  </section>
</template>
