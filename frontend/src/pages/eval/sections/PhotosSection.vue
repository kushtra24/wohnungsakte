<script setup>
import { computed, ref, watch } from 'vue'
import BaseButton from '@/components/base/BaseButton.vue'
import { useShowMore } from '@/composables/useShowMore'
import FilterTabs from '../components/FilterTabs.vue'
import PhotoCard from '../components/PhotoCard.vue'

const props = defineProps({
  photos: { type: Array, required: true },
  counts: { type: Object, required: true },
  options: { type: Array, required: true },
  ignore: { type: String, required: true },
  reloadKey: { type: Object, required: true }, // changes when the server's data was loaded again
})
defineEmits(['change'])

const filters = { all: () => true, open: (p) => !p.type, suggested: (p) => p.suggested }
const filter = ref('all')
const names = ref(new Set())
// Picked once per filter or load: a photo must not vanish while its type is being chosen.
watch(
  [filter, () => props.reloadKey],
  () => (names.value = new Set(props.photos.filter(filters[filter.value]).map((p) => p.name))),
  { immediate: true },
)
const { visible, hidden, showAll } = useShowMore(() => props.photos.filter((p) => names.value.has(p.name)), 24)

const tabs = computed(() => [
  { value: 'all', label: 'Alle', count: props.counts.all },
  { value: 'open', label: 'Offen', count: props.counts.open },
  { value: 'suggested', label: 'Vorschläge', count: props.counts.suggested },
])
const selectOptions = computed(() => [
  { value: '', label: '— offen —' },
  ...props.options.map((o) => ({ value: o.id, label: o.title })),
  { value: props.ignore, label: 'Ignorieren' },
])
</script>

<template>
  <section aria-label="Fotos" class="flex flex-col gap-4">
    <FilterTabs v-model="filter" :tabs="tabs" />
    <ul v-if="visible.length" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      <PhotoCard
        v-for="photo in visible"
        :key="photo.name"
        :photo="photo"
        :options="selectOptions"
        @change="$emit('change', photo, $event)"
      />
    </ul>
    <p v-else class="text-body text-on-surface-variant">Hier ist nichts mehr zu tun.</p>
    <BaseButton v-if="hidden" variant="ghost" class="self-center" @click="showAll = true">
      {{ hidden }} weitere anzeigen
    </BaseButton>
  </section>
</template>
