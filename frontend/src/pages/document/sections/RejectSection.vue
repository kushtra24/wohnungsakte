<script setup>
import BaseButton from '@/components/base/BaseButton.vue'

defineProps({ busy: { type: String, required: true } })
const emit = defineEmits(['reject'])

function ask() {
  if (window.confirm('Dokument verwerfen? Es zählt dann nicht mehr für Checkliste, AfA, E1 und Chat.')) emit('reject')
}
</script>

<template>
  <section class="flex">
    <BaseButton variant="danger" class="w-full" :loading="busy === 'reject'" :disabled="!!busy" @click="ask">
      Dokument verwerfen
    </BaseButton>
  </section>
</template>
