<script setup>
import BaseIcon from '@/components/base/BaseIcon.vue'
import AppLogo from './AppLogo.vue'
import AvatarMenu from './AvatarMenu.vue'
import DesktopNav from './DesktopNav.vue'
import FlatSwitcher from './FlatSwitcher.vue'
import { evalItem } from './navItems'
</script>

<template>
  <header class="sticky top-0 z-20 border-b border-outline-variant bg-surface-lowest">
    <div class="mx-auto flex max-w-[1200px] flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2 lg:flex-nowrap lg:px-6">
      <RouterLink :to="{ name: 'dashboard' }" aria-label="Wohnungsakte, zur Checkliste"><AppLogo /></RouterLink>
      <!-- phone: own row below; from sm on next to the logo -->
      <FlatSwitcher class="order-last w-full sm:order-none sm:w-64 lg:w-56 xl:w-64" />
      <DesktopNav class="ml-auto hidden lg:flex" />
      <a
        :href="evalItem.href"
        class="ml-auto hidden items-center gap-1 rounded-full border border-outline-variant px-4 py-1 text-label-sm text-on-surface-variant hover:bg-surface-low lg:inline-flex"
      >
        <BaseIcon :name="evalItem.icon" :size="16" />{{ evalItem.label }}
      </a>
      <AvatarMenu class="ml-auto lg:ml-0" />
    </div>
  </header>
</template>
