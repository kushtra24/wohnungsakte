<script setup>
import { ref } from 'vue'
import BaseButton from '@/components/base/BaseButton.vue'

// A button that opens the camera or the file dialog and emits the chosen files.
defineOptions({ inheritAttrs: false }) // variant, icon, class … go to the button
defineProps({
  accept: { type: String, required: true },
  camera: Boolean, // phones open the camera directly, computers the file dialog
  multiple: Boolean,
})
const emit = defineEmits(['pick'])
const input = ref(null)

function picked(event) {
  emit('pick', [...event.target.files])
  event.target.value = '' // so the same file can be chosen again
}
</script>

<template>
  <BaseButton v-bind="$attrs" @click="input.click()"><slot /></BaseButton>
  <input
    ref="input"
    type="file"
    hidden
    :accept="accept"
    :multiple="multiple"
    :capture="camera ? 'environment' : undefined"
    @change="picked"
  />
</template>
