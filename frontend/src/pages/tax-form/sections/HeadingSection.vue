<script setup>
import { computed } from 'vue'
import BaseIcon from '@/components/base/BaseIcon.vue'

const props = defineProps({
  form: { type: String, required: true },
  year: { type: Number, required: true },
  data: { type: Object, default: null },
})

const title = computed(() => (props.form === 'e1' ? 'Einkommensteuer E1' : 'Vermietung E1b'))
const other = computed(() => (props.form === 'e1' ? { name: 'e1b', label: 'Beilage E1b' } : { name: 'e1', label: 'Zur E1' }))
const link = 'inline-flex min-h-9 items-center gap-1 hover:underline'
</script>

<template>
  <section class="min-w-0">
    <h1 class="font-display text-display lg:text-display-lg">{{ title }} {{ year }}</h1>
    <p class="flex flex-wrap items-center gap-x-4 text-label-sm text-primary">
      <a v-if="data?.source" :href="data.source" target="_blank" rel="noreferrer" :class="link">
        Offizielles Formular <BaseIcon name="open_in_new" :size="14" />
      </a>
      <a v-if="data?.help" :href="data.help" target="_blank" rel="noreferrer" :class="link">
        Ausfüllhilfe <BaseIcon name="open_in_new" :size="14" />
      </a>
      <RouterLink :to="{ name: other.name }" :class="link">
        {{ other.label }} <BaseIcon name="chevron_right" :size="14" />
      </RouterLink>
    </p>
  </section>
</template>
