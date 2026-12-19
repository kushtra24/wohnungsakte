<script setup>
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'

defineProps({
  counts: { type: Object, required: true },
  unsaved: Boolean,
  busy: Boolean,
  error: { type: String, default: '' },
  result: { type: Object, default: null }, // { suggested, failed }
})
defineEmits(['suggest', 'accept-all'])
</script>

<template>
  <section
    v-if="counts.open || counts.suggested || result"
    class="flex flex-col gap-4 rounded-xl bg-primary-container p-4 text-on-primary-container sm:p-6"
  >
    <div class="flex flex-col gap-1">
      <h2 class="font-display text-headline">KI-Vorschläge</h2>
      <p class="max-w-prose text-body text-pretty text-inverse-primary">
        Gemini schlägt für jedes offene Foto einen Typ vor. Die Fotos werden dafür an Google geschickt, das kostet ein
        paar Cent. Ein Vorschlag zählt erst, wenn du ihn bestätigst.
      </p>
    </div>
    <p v-if="result" role="status" class="text-body">
      Neue Vorschläge: {{ result.suggested }}.
      <template v-if="result.failed">Fehlgeschlagen: {{ result.failed }}, bitte nochmal versuchen.</template>
    </p>
    <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
    <div class="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
      <BaseButton
        v-if="counts.open"
        variant="surface"
        icon="wand_stars"
        :loading="busy"
        :disabled="unsaved"
        @click="$emit('suggest')"
      >
        {{ busy ? 'Läuft … (bis zu 2 Minuten)' : `Vorschläge holen (${counts.open} offen)` }}
      </BaseButton>
      <BaseButton
        v-if="counts.suggested"
        class="border border-inverse-primary/40"
        :disabled="busy"
        @click="$emit('accept-all')"
      >
        Alle Vorschläge übernehmen ({{ counts.suggested }})
      </BaseButton>
    </div>
    <p v-if="counts.open && unsaved" class="text-body">Speichere zuerst deine Änderungen, dann kannst du Vorschläge holen.</p>
    <p v-if="counts.suggested" class="text-body text-inverse-primary">
      Schau dir die Vorschläge an: ungeprüft übernommen, wirkt die KI im Eval besser, als sie ist.
    </p>
  </section>
</template>
