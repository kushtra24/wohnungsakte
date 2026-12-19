<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { uploadDocument } from '@/api/documents'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseFilePicker from '@/components/base/BaseFilePicker.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseSelect from '@/components/base/BaseSelect.vue'

const props = defineProps({ year: { type: Number, required: true } })

const router = useRouter()
// starts with the header's year, but a single document can belong to another one
const taxYear = ref(props.year)
watch(() => props.year, (y) => (taxYear.value = y))
const years = computed(() => [props.year + 1, props.year, props.year - 1].map((y) => ({ value: y, label: String(y) })))
// The phone camera returns one photo at a time, so pages are collected before uploading.
const files = ref([])
const uploading = ref(false)
const error = ref('')

async function upload() {
  uploading.value = true
  error.value = ''
  try {
    const { id } = await uploadDocument(files.value, taxYear.value)
    await router.push({ name: 'document', params: { id } })
  } catch (e) {
    error.value = e.message
    uploading.value = false
  }
}
</script>

<template>
  <section class="flex flex-col justify-between gap-4 rounded-xl bg-primary-container p-4 text-on-primary-container sm:p-6">
    <div class="flex flex-col gap-1">
      <h2 class="font-display text-headline">Beleg hochladen</h2>
      <p class="text-body text-pretty text-inverse-primary">
        Datei auswählen oder Seite für Seite fotografieren. Alle Seiten zusammen werden ein Dokument.
      </p>
    </div>

    <div class="flex flex-col gap-2">
      <div class="flex items-center justify-between gap-2 text-label-sm text-inverse-primary">
        <span aria-hidden="true">Steuerjahr</span>
        <BaseSelect v-model="taxYear" label="Steuerjahr" tone="primary" :options="years" />
      </div>

      <ol v-if="files.length" class="flex flex-col gap-1" aria-label="Ausgewählte Seiten">
        <li v-for="(file, n) in files" :key="n" class="flex items-center gap-2 rounded-md bg-primary pl-4 text-body">
          <span class="min-w-0 flex-1 truncate">{{ n + 1 }}. {{ file.name }}</span>
          <button
            type="button"
            class="flex size-11 shrink-0 items-center justify-center"
            :aria-label="`Seite ${n + 1} entfernen`"
            :disabled="uploading"
            @click="files.splice(n, 1)"
          >
            <BaseIcon name="close" :size="18" />
          </button>
        </li>
      </ol>

      <div class="grid grid-cols-2 gap-2">
        <BaseFilePicker
          accept="image/*"
          camera
          variant="surface"
          icon="photo_camera"
          :disabled="uploading"
          @pick="files.push(...$event)"
        >
          Kamera
        </BaseFilePicker>
        <BaseFilePicker
          accept="image/*,application/pdf"
          multiple
          icon="upload_file"
          class="border border-inverse-primary/40"
          :disabled="uploading"
          @pick="files.push(...$event)"
        >
          Datei
        </BaseFilePicker>
      </div>

      <BaseButton v-if="files.length" variant="surface" :loading="uploading" @click="upload">
        {{ uploading ? 'Wird gelesen …' : 'Hochladen und prüfen' }}
      </BaseButton>
      <BaseAlert v-if="error" tone="error">{{ error }}</BaseAlert>
    </div>
  </section>
</template>
