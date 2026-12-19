<script setup>
import BaseIcon from '@/components/base/BaseIcon.vue'
import NavLink from './NavLink.vue'
import { navItems } from './navItems'
</script>

<template>
  <nav
    aria-label="Hauptnavigation"
    class="fixed inset-x-0 bottom-0 z-20 grid grid-cols-5 border-t border-outline-variant bg-surface-lowest pb-[env(safe-area-inset-bottom)]"
  >
    <NavLink
      v-for="item in navItems"
      :key="item.label"
      :item="item"
      class="group flex min-h-16 flex-col items-center justify-center gap-1 text-label-sm text-on-surface-variant aria-[current=page]:text-primary"
    >
      <span class="flex rounded-full px-4 py-0.5 group-aria-[current=page]:bg-secondary-container">
        <BaseIcon :name="item.icon" />
      </span>
      {{ item.label }}
    </NavLink>
  </nav>
</template>
