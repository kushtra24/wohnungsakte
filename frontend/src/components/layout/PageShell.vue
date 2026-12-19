<script setup>
import AppHeader from './AppHeader.vue'
</script>

<template>
  <AppHeader>
    <template v-if="$slots.header" #default><slot name="header" /></template>
  </AppHeader>
  <main class="mx-auto flex w-full max-w-[1200px] flex-col gap-6 px-4 pt-4 pb-8 lg:px-6 lg:py-6">
    <slot />
  </main>
</template>
