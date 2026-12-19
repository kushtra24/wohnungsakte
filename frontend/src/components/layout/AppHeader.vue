<script setup>
import { ref } from 'vue'
import BaseIcon from '@/components/base/BaseIcon.vue'
import AppLogo from './AppLogo.vue'
import FlatSwitcher from './FlatSwitcher.vue'
import SideMenu from './SideMenu.vue'
import YearSelect from './YearSelect.vue'

const menuOpen = ref(false)
</script>

<template>
  <header class="sticky top-0 z-20 border-b border-outline-variant bg-surface-lowest">
    <div class="mx-auto flex max-w-[1200px] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2 lg:flex-nowrap lg:px-6">
      <!-- a page can show its own title instead of the logo on small screens -->
      <div v-if="$slots.default" class="min-w-0 flex-1 lg:hidden"><slot /></div>
      <RouterLink
        :to="{ name: 'dashboard' }"
        :class="{ 'hidden lg:block': $slots.default }"
        aria-label="Woonaktis, zur Checkliste"
      >
        <AppLogo class="h-9 w-auto" />
      </RouterLink>
      <!-- phone: own row below; from sm on next to the logo -->
      <div class="order-last flex w-full items-start gap-2 sm:order-none sm:w-auto">
        <FlatSwitcher class="flex-1 sm:w-48 sm:flex-none md:w-64" />
        <YearSelect v-if="$route.meta.year" class="shrink-0" />
      </div>
      <button
        type="button"
        class="-mr-2 ml-auto flex size-11 shrink-0 items-center justify-center rounded-full hover:bg-surface-low"
        aria-label="Menü öffnen"
        aria-haspopup="dialog"
        @click="menuOpen = true"
      >
        <BaseIcon name="menu" />
      </button>
    </div>
    <SideMenu v-if="menuOpen" @close="menuOpen = false" />
  </header>
</template>
