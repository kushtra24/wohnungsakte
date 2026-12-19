<script setup>
import AppHeader from './AppHeader.vue'
import MobileNav from './MobileNav.vue'
</script>

<template>
  <AppHeader />
  <main class="mx-auto flex w-full max-w-[1200px] flex-col gap-6 px-4 pt-4 pb-28 lg:px-6 lg:py-6">
    <slot />
  </main>
  <MobileNav class="lg:hidden" />
</template>
