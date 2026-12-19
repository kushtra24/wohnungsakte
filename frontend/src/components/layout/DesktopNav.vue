<script setup>
import NavLink from './NavLink.vue'
import { navItems } from './navItems'
</script>

<template>
  <nav aria-label="Hauptnavigation" class="flex items-center gap-1">
    <NavLink
      v-for="item in navItems"
      :key="item.label"
      :item="item"
      class="rounded-full px-4 py-1 text-label text-on-surface-variant hover:bg-surface-low aria-[current=page]:bg-inverse-surface aria-[current=page]:text-inverse-on-surface"
    >
      {{ item.label }}
    </NavLink>
  </nav>
</template>
