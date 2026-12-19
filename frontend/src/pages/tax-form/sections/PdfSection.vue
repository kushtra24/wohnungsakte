<script setup>
import { formPdfUrl } from '@/api/forms'
import BaseIcon from '@/components/base/BaseIcon.vue'

defineProps({
  data: { type: Object, required: true },
  unsaved: Boolean,
  openCount: { type: Number, required: true },
})
</script>

<template>
  <section class="flex flex-col gap-4 rounded-xl bg-primary-container p-4 text-on-primary-container sm:p-6">
    <h2 class="font-display text-headline">Fertig ausfüllen</h2>
    <template v-if="data.has_template">
      <p v-if="unsaved" class="text-body">Speichere zuerst deine Änderungen, dann kannst du das PDF herunterladen.</p>
      <template v-else>
        <a
          :href="formPdfUrl(data.form, data.year)"
          download
          class="flex min-h-12 items-center justify-center gap-2 rounded-full bg-surface-lowest px-4 py-2 text-label text-on-surface hover:bg-surface-low"
        >
          <BaseIcon name="download" />{{ data.name }} {{ data.year }} vorausgefüllt herunterladen (PDF)
        </a>
        <p v-if="openCount" class="text-body">
          Es {{ openCount === 1 ? 'fehlt noch 1 Pflichtangabe' : `fehlen noch ${openCount} Pflichtangaben` }}, sie
          {{ openCount === 1 ? 'bleibt' : 'bleiben' }} im PDF leer.
        </p>
      </template>
      <p class="text-body text-inverse-primary">
        Vor dem Abschicken jede Seite durchsehen, Datum eintragen und unterschreiben.
        <template v-if="data.form === 'e1'">Die Beilage E1b (und L1k) gehört dazu.</template>
      </p>
    </template>
    <p v-else class="text-body">
      Speichere das leere Formular
      <a :href="data.source" target="_blank" rel="noreferrer" class="font-semibold underline">
        {{ data.name }} {{ data.year }} vom BMF</a>
      als <code class="wrap-anywhere">{{ data.template_path }}</code>. Dann füllt es die App aus.
    </p>
  </section>
</template>
