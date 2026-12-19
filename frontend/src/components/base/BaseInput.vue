<script setup>
import { useId } from 'vue'

defineOptions({ inheritAttrs: false })
defineProps({ label: { type: String, required: true } })
const model = defineModel({ type: String })
const id = useId()
</script>

<template>
  <div class="flex flex-col gap-1">
    <label :for="id" class="text-label">{{ label }}</label>
    <!-- 16px text: iOS zooms into smaller inputs -->
    <input
      :id="id"
      v-model="model"
      v-bind="$attrs"
      class="min-h-11 w-full rounded-md border border-outline-variant bg-surface-lowest px-4 text-base"
    />
  </div>
</template>
