<script setup>
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import MarkdownText from '@/components/base/MarkdownText.vue'
import { formatDate } from '@/utils/format'

defineProps({ data: { type: Object, required: true }, busy: { type: String, default: '' } })
defineEmits(['check'])
</script>

<template>
  <section class="flex min-w-0 flex-col gap-2">
    <BaseSectionHeading :title="`Was ist neu für ${data.year}?`" />
    <p class="text-body text-on-surface-variant">
      Einmal im Jahr, vor dem 1. April: Das Antwortmodell sucht in offiziellen Quellen nach Änderungen beim Gesetz und dem
      neuen Indexwert und erklärt sie einfach. Rechnen tut nur die App.
    </p>
    <BaseCard v-if="data.check" class="flex flex-col gap-2 p-4">
      <p class="text-label-sm text-on-surface-variant">Geprüft am {{ formatDate(data.check.date) }} · {{ data.check.model }}</p>
      <MarkdownText :text="data.check.text" />
    </BaseCard>
    <BaseButton variant="outline" class="self-start" :loading="busy === 'check'" :disabled="!!busy" @click="$emit('check')">
      {{ data.check ? 'Nochmal prüfen' : `Für ${data.year} prüfen` }}
    </BaseButton>
    <p v-if="busy === 'check'" class="text-body text-on-surface-variant">Das dauert bis zu einer Minute.</p>
  </section>
</template>
