<script setup>
import { ref } from 'vue'
import { evalPhotoUrl, evalThumbUrl } from '@/api/eval'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseSelectField from '@/components/base/BaseSelectField.vue'

defineProps({ photo: { type: Object, required: true }, options: { type: Array, required: true } })
defineEmits(['change']) // { type } | { split } | {} (confirm the suggestion as it is)
const failed = ref(false)
</script>

<template>
  <BaseCard as="li" class="flex min-w-0 flex-col gap-2 p-4" :class="{ 'border-warning bg-warning-container/40': photo.suggested }">
    <a
      :href="evalPhotoUrl(photo.name)"
      target="_blank"
      :aria-label="`Foto ${photo.number} groß anzeigen`"
      class="flex h-56 items-center justify-center overflow-hidden rounded-md border border-outline-variant bg-surface-low text-outline"
    >
      <BaseIcon v-if="failed" name="description" :size="40" />
      <img v-else :src="evalThumbUrl(photo.name)" alt="" loading="lazy" class="size-full object-contain" @error="failed = true" />
    </a>
    <div class="flex items-center justify-between gap-2">
      <span class="min-w-0 truncate text-label-sm text-on-surface-variant" :title="photo.name">
        {{ photo.number }}. {{ photo.name }}
      </span>
      <BaseBadge v-if="photo.suggested" tone="warning">Vorschlag</BaseBadge>
      <BaseBadge v-else-if="photo.document" tone="info">Dok. {{ photo.document }} · S. {{ photo.page }}</BaseBadge>
      <BaseBadge v-else-if="!photo.type">offen</BaseBadge>
    </div>
    <BaseSelectField
      :model-value="photo.type"
      label="Dokumenttyp"
      :options="options"
      @update:model-value="$emit('change', { type: $event, split: false })"
    />
    <BaseButton v-if="photo.suggested" variant="surface" icon="check_circle" @click="$emit('change', {})">Stimmt</BaseButton>
    <label v-else-if="photo.canSplit" class="flex min-h-11 items-center gap-2 text-body">
      <input
        type="checkbox"
        class="size-5 accent-primary"
        :checked="photo.split"
        @change="$emit('change', { split: $event.target.checked })"
      />
      Hier beginnt ein neues Dokument
    </label>
  </BaseCard>
</template>
