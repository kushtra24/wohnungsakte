<script setup>
import { onMounted, ref, useId } from 'vue'
import BaseIcon from './BaseIcon.vue'

// Show it with v-if. The native dialog handles focus, Escape and the page behind it.
const props = defineProps({
  title: { type: String, required: true },
  unsaved: Boolean, // ask before closing
})
defineEmits(['close'])
const dialog = ref(null)
const titleId = useId()
onMounted(() => dialog.value.showModal())
const close = () => {
  if (!props.unsaved || window.confirm('Auswahl verwerfen?')) dialog.value.close()
}
</script>

<template>
  <!-- a click on the dialog itself is a click on the backdrop: the content covers the rest -->
  <dialog
    ref="dialog"
    :aria-labelledby="titleId"
    class="m-auto max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-xl overflow-y-auto overscroll-contain rounded-xl bg-surface-lowest text-on-surface shadow-lg backdrop:bg-inverse-surface/60"
    @close="$emit('close')"
    @cancel.prevent="close"
    @click.self="close"
  >
    <div class="flex flex-col gap-4 p-4 sm:p-6">
      <div class="flex items-start justify-between gap-2">
        <h2 :id="titleId" class="min-w-0 pt-2 font-display text-headline wrap-anywhere">{{ title }}</h2>
        <button
          type="button"
          aria-label="Schließen"
          class="flex size-11 shrink-0 items-center justify-center rounded-full hover:bg-surface-low"
          @click="close"
        >
          <BaseIcon name="close" />
        </button>
      </div>
      <slot />
    </div>
  </dialog>
</template>
