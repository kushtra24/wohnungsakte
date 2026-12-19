<script setup>
import { useAuth } from '@/composables/useAuth'
import { useFlats } from '@/composables/useFlats'
import YearSwitcher from '../components/YearSwitcher.vue'

const year = defineModel('year', { type: Number, required: true })
const { user } = useAuth()
const { current } = useFlats()
</script>

<template>
  <section class="flex flex-wrap items-end justify-between gap-4">
    <div class="min-w-0">
      <p class="text-body wrap-break-word text-on-surface-variant">{{ user?.name }} · {{ current.label }}</p>
      <h1 class="font-display text-display lg:text-display-lg">Checkliste {{ year }}</h1>
    </div>
    <YearSwitcher v-model="year" />
  </section>
</template>
