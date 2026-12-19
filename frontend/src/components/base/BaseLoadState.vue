<script setup>
import BaseAlert from './BaseAlert.vue'
import BaseButton from './BaseButton.vue'

// Shown until a page has its data: loading text, or the error with a retry button.
defineProps({ error: { type: String, required: true } })
defineEmits(['retry'])
</script>

<template>
  <BaseAlert v-if="error" tone="error">
    <p>{{ error }}</p>
    <BaseButton variant="surface" class="mt-2" @click="$emit('retry')">Nochmal versuchen</BaseButton>
  </BaseAlert>
  <p v-else role="status" class="text-body text-on-surface-variant">Wird geladen …</p>
</template>
