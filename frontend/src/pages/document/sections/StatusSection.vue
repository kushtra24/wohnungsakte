<script setup>
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'

// What went wrong or is still running. Renders nothing for documents without such a state.
defineProps({ document: { type: Object, required: true }, busy: { type: String, required: true } })
defineEmits(['retry', 'reload'])
</script>

<template>
  <BaseAlert v-if="document.state === 'error'" tone="error">
    <p class="line-clamp-6 wrap-break-word">{{ document.note ?? 'Bei der Verarbeitung ist ein Fehler passiert.' }}</p>
    <BaseButton variant="surface" class="mt-2" :loading="busy === 'retry'" :disabled="!!busy" @click="$emit('retry')">
      {{ busy === 'retry' ? 'Wird gelesen …' : 'Nochmal versuchen' }}
    </BaseButton>
  </BaseAlert>
  <BaseAlert v-else-if="document.state === 'retake'" tone="error">
    <p><strong>Bitte neu fotografieren:</strong> {{ document.note }}</p>
    <p class="mt-1">Lade das Dokument auf der Checkliste neu hoch und verwirf dieses hier.</p>
  </BaseAlert>
  <BaseAlert v-else-if="document.state === 'processing'">
    <p>Das Dokument wird gerade gelesen.</p>
    <BaseButton variant="surface" class="mt-2" @click="$emit('reload')">Aktualisieren</BaseButton>
  </BaseAlert>
  <BaseAlert v-else-if="document.state === 'rejected'">
    Dieses Dokument ist verworfen. Es zählt nicht für Checkliste, AfA, E1 und Chat.
  </BaseAlert>
</template>
