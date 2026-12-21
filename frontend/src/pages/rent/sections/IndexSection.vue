<script setup>
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseSectionHeading from '@/components/base/BaseSectionHeading.vue'

defineProps({ data: { type: Object, required: true }, busy: { type: String, default: '' } })
defineEmits(['update'])
</script>

<template>
  <section class="flex min-w-0 flex-col gap-2">
    <BaseSectionHeading title="Verbraucherpreisindex 2020" />
    <p class="text-body text-on-surface-variant">Jahresdurchschnitte von Statistik Austria. Der neue Wert erscheint meist im Jänner.</p>
    <BaseCard as="ul" class="grid grid-cols-3 gap-2 p-4 sm:grid-cols-6">
      <li v-for="i in data.index" :key="i.year" class="flex flex-col">
        <span class="text-label-sm text-on-surface-variant">{{ i.year }}</span>
        <span class="text-title tabular-nums">{{ i.value.replace('.', ',') }}</span>
      </li>
    </BaseCard>
    <div class="flex flex-wrap items-center gap-2">
      <BaseButton variant="outline" :loading="busy === 'index'" :disabled="!!busy" @click="$emit('update')">Index aktualisieren</BaseButton>
      <a :href="data.vpi_source" target="_blank" rel="noopener" class="py-2 text-label-sm text-primary hover:underline">Tabelle bei Statistik Austria</a>
    </div>
    <p class="text-label-sm text-on-surface-variant">
      Gesetz: <a :href="data.source" target="_blank" rel="noopener" class="text-primary hover:underline">Mieten-Wertsicherungsgesetz (RIS)</a> ·
      <a :href="data.explained" target="_blank" rel="noopener" class="text-primary hover:underline">einfach erklärt (Sozialministerium)</a> ·
      <a :href="data.mrg_source" target="_blank" rel="noopener" class="text-primary hover:underline">welche Wohnung (§ 1 MRG)</a>
    </p>
  </section>
</template>
