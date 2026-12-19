<script setup>
import { computed, nextTick, ref } from 'vue'
import BaseSelect from '@/components/base/BaseSelect.vue'
import { useFlats } from '@/composables/useFlats'

const NEW = 'new'
const { flats, current } = useFlats()
const options = [
  ...flats.map((f) => ({ value: f.id, label: f.label })),
  { value: NEW, label: '+ Neue Wohnung hinzufügen …' },
]
const selected = ref(current.value.id)
const showHint = ref(false)

const value = computed({
  get: () => selected.value,
  async set(id) {
    selected.value = id
    showHint.value = id === NEW
    if (id === NEW) {
      await nextTick() // let the select show "new" first, otherwise it would not jump back
      selected.value = current.value.id
    } else {
      current.value = flats.find((f) => f.id === id)
    }
  },
})
</script>

<template>
  <div class="min-w-0">
    <BaseSelect v-model="value" label="Wohnung wählen" icon="apartment" :options="options" class="w-full" />
    <p v-if="showHint" role="status" class="mt-1 px-2 text-label-sm text-on-surface-variant">
      Neue Wohnungen kommen in der nächsten Phase.
    </p>
  </div>
</template>
