<script setup>
import { computed } from 'vue'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseFilePicker from '@/components/base/BaseFilePicker.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseSelect from '@/components/base/BaseSelect.vue'

const props = defineProps({
  accept: { type: String, required: true },
  documentTypes: { type: Array, required: true }, // file endings that can also become a document
  busy: Boolean,
  error: { type: String, default: '' },
  continues: Boolean, // an existing conversation
})
const emit = defineEmits(['send'])
const text = defineModel('text', { type: String, required: true })
const file = defineModel('file', { type: Object, default: null })
const asDocument = defineModel('asDocument', { type: Boolean, required: true })
const year = defineModel('year', { type: Number, required: true })

const canBeDocument = computed(() => props.documentTypes.some((end) => file.value?.name.toLowerCase().endsWith(end)))
const years = [1, 0, -1].map((n) => year.value + n).map((y) => ({ value: y, label: String(y) }))
const canSend = computed(() => !props.busy && (!!text.value.trim() || !!file.value))

function send() {
  if (canSend.value) emit('send')
}
// Enter sends where there is a real keyboard; on the phone it stays a new line
function enter(event) {
  if (event.shiftKey || event.isComposing || !window.matchMedia('(pointer: fine)').matches) return
  event.preventDefault()
  send()
}
</script>

<template>
  <form
    class="sticky bottom-[calc(0.5rem+env(safe-area-inset-bottom))] z-10 flex flex-col gap-2 rounded-xl border border-outline-variant bg-surface-lowest p-2 shadow-lg sm:p-4 lg:bottom-4"
    @submit.prevent="send"
  >
    <BaseAlert v-if="error" tone="error">Nicht gesendet: {{ error }}</BaseAlert>
    <div v-if="file" class="flex flex-col gap-1">
      <div class="flex items-center gap-2 rounded-md bg-surface-low pl-4 text-body">
        <BaseIcon name="attach_file" :size="18" />
        <span class="min-w-0 flex-1 truncate">{{ file.name }}</span>
        <button type="button" class="flex size-11 shrink-0 items-center justify-center" aria-label="Anhang entfernen" @click="file = null">
          <BaseIcon name="close" :size="18" />
        </button>
      </div>
      <div v-if="canBeDocument" class="flex flex-wrap items-center gap-x-4 text-label-sm text-on-surface-variant">
        <label class="flex min-h-11 items-center gap-2">
          <input v-model="asDocument" type="checkbox" class="size-5 accent-primary" />auch als Dokument ablegen
        </label>
        <label v-if="asDocument" class="flex items-center gap-2">
          Steuerjahr <BaseSelect v-model="year" label="Steuerjahr des Dokuments" :options="years" />
        </label>
      </div>
    </div>
    <div class="flex items-end gap-2">
      <BaseFilePicker
        :accept="accept"
        variant="ghost"
        icon="attach_file"
        class="size-11 shrink-0 bg-surface-low px-0"
        aria-label="Foto, PDF, E-Mail (.eml) oder Text anhängen"
        title="Foto, PDF, .eml oder .txt anhängen"
        :disabled="busy"
        @pick="file = $event[0] ?? file"
      />
      <!-- 16px text: iOS zooms into smaller inputs -->
      <textarea
        v-model="text"
        rows="1"
        aria-label="Nachricht"
        :placeholder="continues ? 'Weiterfragen …' : 'Frage, Notiz oder E-Mail …'"
        class="field-sizing-content max-h-40 min-h-11 min-w-0 flex-1 resize-none rounded-[22px] border border-outline-variant bg-surface-low px-4 py-2 text-base"
        @keydown.enter="enter"
      />
      <BaseButton type="submit" :loading="busy" :disabled="!canSend">Senden</BaseButton>
    </div>
  </form>
</template>
