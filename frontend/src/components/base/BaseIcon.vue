<script setup>
import icons from './icons'

defineProps({
  name: { type: String, required: true, validator: (name) => name in icons },
  size: { type: Number, default: 20 },
})
</script>

<template>
  <!-- v-html is safe here: the SVGs come from the icon package, never from data -->
  <span
    class="inline-block shrink-0 [&>svg]:size-full [&>svg]:fill-current"
    :style="{ width: `${size}px`, height: `${size}px` }"
    aria-hidden="true"
    v-html="icons[name]"
  />
</template>
