<script setup>
// One navigation entry, whether its page is already in Vue (`to`) or not (`href`).
defineProps({ item: { type: Object, required: true } })
</script>

<template>
  <RouterLink v-if="item.to" :to="item.to"><slot /></RouterLink>
  <a v-else :href="item.href"><slot /></a>
</template>
