<script setup>
import { useAuth } from '@/composables/useAuth'
import { useFlats } from '@/composables/useFlats'

defineProps({ year: { type: Number, required: true } })
const { user } = useAuth()
const { current } = useFlats()
</script>

<template>
  <section class="min-w-0">
    <p class="text-body wrap-break-word text-on-surface-variant">{{ user?.name }} · {{ current.label }}</p>
    <h1 class="font-display text-display lg:text-display-lg">Checkliste {{ year }}</h1>
  </section>
</template>
