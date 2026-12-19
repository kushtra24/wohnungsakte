<script setup>
import BaseButton from '@/components/base/BaseButton.vue'

defineProps({ year: { type: Number, required: true }, canAdd: Boolean })
defineEmits(['add', 'import'])
</script>

<template>
  <section class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
    <div class="min-w-0">
      <p class="text-body text-on-surface-variant">Es zählt der Tag der Zahlung</p>
      <h1 class="font-display text-display lg:text-display-lg">Einnahmen &amp; Ausgaben {{ year }}</h1>
    </div>
    <div class="flex shrink-0 flex-wrap gap-2">
      <BaseButton variant="outline" icon="upload_file" class="flex-1" :disabled="!canAdd" @click="$emit('import')">Kontoauszug</BaseButton>
      <BaseButton icon="add" class="flex-1 whitespace-nowrap" :disabled="!canAdd" @click="$emit('add')">Eintrag hinzufügen</BaseButton>
    </div>
  </section>
</template>
