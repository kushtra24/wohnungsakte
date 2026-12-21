<script setup>
import { yearFolderUrl } from '@/api/deadlines'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'

defineProps({ year: { type: Number, required: true }, allowed: Boolean })
</script>

<template>
  <BaseCard as="section" class="flex flex-col gap-4 p-4 sm:p-6">
    <BaseSectionHeading :title="`Jahresordner ${year}`" />
    <p class="text-body text-on-surface-variant">
      Eine ZIP-Datei mit allem zum Steuerjahr: Belege nach Art sortiert, deine Einträge als Tabelle, E1 und E1b, und eine
      Übersicht, was noch fehlt. Praktisch, wenn das Finanzamt nachfragt. Es sind nur bestätigte Dokumente dabei.
    </p>
    <template v-if="allowed">
      <a
        :href="yearFolderUrl(year)"
        download
        class="inline-flex min-h-11 items-center justify-center gap-2 rounded-full border border-outline-variant px-4 py-2 text-label text-on-surface-variant hover:bg-surface-low"
      >
        <BaseIcon name="download" />Jahresordner herunterladen
      </a>
      <p class="text-label-sm text-on-surface-variant">Nicht verschlüsselt, enthält persönliche Daten.</p>
    </template>
    <p v-else class="text-body">Das geht nur am Computer, auf dem die App läuft.</p>
  </BaseCard>
</template>
