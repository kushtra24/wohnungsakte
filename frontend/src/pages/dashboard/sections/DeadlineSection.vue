<script setup>
import { computed } from 'vue'
import BaseAlert from '@/components/base/BaseAlert.vue'
import { useYear } from '@/composables/useYear'
import { daysText } from '@/utils/deadlines'
import { formatDate } from '@/utils/format'

// Deadlines of every tax year that are overdue or coming up.
const props = defineProps({ deadlines: { type: Array, required: true } })
const { setYear } = useYear()
const overdue = computed(() => props.deadlines.some((d) => d.state === 'overdue'))
</script>

<template>
  <BaseAlert :tone="overdue ? 'warning' : 'info'">
    <ul class="flex flex-col gap-2">
      <li v-for="d in deadlines" :key="`${d.id}-${d.year}`">
        <RouterLink :to="{ name: 'deadlines' }" class="underline-offset-2 hover:underline" @click="setYear(d.year)">
          <span class="text-title">{{ d.title }}</span>
          <span class="block tabular-nums">{{ formatDate(d.date) }}, {{ daysText(d.days) }}</span>
        </RouterLink>
      </li>
    </ul>
    <p v-if="overdue" class="mt-2">Schon erledigt? Dann hake es bei den Fristen ab.</p>
  </BaseAlert>
</template>
