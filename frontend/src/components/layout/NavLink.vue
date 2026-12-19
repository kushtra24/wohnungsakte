<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

// One navigation entry.
// Subpages name their navigation entry in the route's meta.nav.
const props = defineProps({ item: { type: Object, required: true } })
const route = useRoute()
const current = computed(() => [route.name, route.meta.nav].includes(props.item.to.name))
</script>

<template>
  <RouterLink :to="item.to" :aria-current="current ? 'page' : undefined"><slot /></RouterLink>
</template>
