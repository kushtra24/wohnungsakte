<script setup>
import BaseCard from '@/components/base/BaseCard.vue'
import BaseCopyButton from '@/components/base/BaseCopyButton.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import RunCard from '../components/RunCard.vue'

defineProps({ runs: { type: Array, required: true }, canRun: Boolean })
const command = 'uv run --env-file .env python -m wohnungsakte.evaluation'
</script>

<template>
  <section class="flex flex-col gap-4">
    <BaseSectionHeading title="Eval-Läufe" />
    <BaseCard v-if="canRun" class="flex flex-col gap-2 p-4">
      <p class="text-body text-on-surface-variant">
        Neuen Lauf im Terminal starten (schickt alle beschrifteten Fotos an Gemini), danach diese Seite neu laden:
      </p>
      <div class="flex items-center justify-between gap-2">
        <code class="min-w-0 text-label-sm wrap-anywhere">{{ command }}</code>
        <BaseCopyButton :text="command" label="Befehl" />
      </div>
    </BaseCard>
    <p v-else class="text-body text-on-surface-variant">Beschrifte und speichere zuerst ein paar Fotos.</p>
    <ul v-if="runs.length" class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      <RunCard v-for="run in runs" :key="run.file" :run="run" />
    </ul>
    <p v-else-if="canRun" class="text-body text-on-surface-variant">Noch kein Lauf.</p>
  </section>
</template>
