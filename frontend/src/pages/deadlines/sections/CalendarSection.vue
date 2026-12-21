<script setup>
import { calendarUrl } from '@/api/deadlines'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'
import { formatDayMonth } from '@/utils/format'

defineProps({ reminders: { type: Array, required: true } })
</script>

<template>
  <BaseCard as="section" class="flex flex-col gap-4 p-4 sm:p-6">
    <BaseSectionHeading title="In den Google Kalender" />
    <p class="text-body text-on-surface-variant">
      Antippen, in Google auf „Speichern“, fertig. Der Eintrag wiederholt sich jedes Jahr, du machst das also nur einmal.
    </p>
    <ul class="flex flex-col divide-y divide-outline-variant">
      <li v-for="r in reminders" :key="r.id" class="flex flex-col gap-2 py-4 first:pt-0 last:pb-0">
        <p class="text-body">
          <span class="text-title tabular-nums">{{ formatDayMonth(r.day) }}</span> {{ r.title }}
        </p>
        <div class="flex flex-wrap gap-2">
          <a
            v-for="e in r.entries"
            :key="e.id"
            :href="e.google"
            target="_blank"
            rel="noreferrer"
            :aria-label="`${e.label}: ${r.title}, in Google Kalender öffnen`"
            class="inline-flex min-h-11 items-center gap-1 rounded-full border border-outline-variant px-4 text-label-sm text-primary hover:bg-surface-low"
          >
            <BaseIcon name="add" :size="18" />{{ e.label }}
          </a>
        </div>
      </li>
    </ul>
    <p class="border-t border-outline-variant pt-4 text-body text-on-surface-variant">
      Lieber alle auf einmal, oder Apple und Outlook?
      <a :href="calendarUrl" download class="inline-flex min-h-9 items-center text-label text-primary hover:underline">
        Datei herunterladen (.ics)
      </a>
    </p>
  </BaseCard>
</template>
