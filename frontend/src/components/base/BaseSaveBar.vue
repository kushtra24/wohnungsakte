<script setup>
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'

defineProps({
  changes: { type: Number, required: true },
  saving: Boolean,
  saved: Boolean,
  error: { type: String, default: '' },
})
</script>

<template>
  <!-- stays in view (above the phone's navigation) while something is unsaved -->
  <div
    class="flex flex-col gap-2"
    :class="{
      'sticky bottom-[calc(0.5rem+env(safe-area-inset-bottom))] z-10 rounded-xl border border-outline-variant bg-surface-lowest p-2 shadow-lg lg:bottom-4':
        changes,
    }"
  >
    <BaseAlert v-if="error" tone="error">Nicht gespeichert: {{ error }}</BaseAlert>
    <div class="flex items-center justify-between gap-2">
      <p role="status" class="pl-2 text-label-sm text-on-surface-variant">
        <template v-if="changes">{{ changes }} nicht gespeichert</template>
        <template v-else-if="saved">Gespeichert</template>
      </p>
      <BaseButton type="submit" :loading="saving" :disabled="!changes">Speichern</BaseButton>
    </div>
  </div>
</template>
