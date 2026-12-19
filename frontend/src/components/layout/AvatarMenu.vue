<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { useAuth } from '@/composables/useAuth'
import { evalItem } from './navItems'

const router = useRouter()
const { user, logout } = useAuth()
const open = ref(false)
const root = ref(null)

const initials = computed(() => {
  const words = (user.value?.name ?? '').split(/[\s.@_-]+/).filter(Boolean)
  return words.slice(0, 2).map((w) => w[0].toUpperCase()).join('')
})

function closeOutside(event) {
  if (!root.value?.contains(event.target)) open.value = false
}
onMounted(() => document.addEventListener('pointerdown', closeOutside))
onBeforeUnmount(() => document.removeEventListener('pointerdown', closeOutside))

function signOut() {
  logout()
  router.push({ name: 'login' })
}
</script>

<template>
  <div ref="root" class="relative" @keydown.esc="open = false">
    <button
      type="button"
      class="flex size-11 items-center justify-center rounded-full bg-primary-container text-label text-on-primary-container lg:size-9"
      aria-label="Benutzermenü"
      :aria-expanded="open"
      @click="open = !open"
    >
      {{ initials }}
    </button>
    <div
      v-if="open"
      class="absolute right-0 z-30 mt-2 w-60 rounded-lg border border-outline-variant bg-surface-lowest p-2 shadow-lg"
    >
      <p class="truncate px-2 py-1 text-title">{{ user?.name }}</p>
      <p class="px-2 pb-2 text-label-sm text-on-surface-variant">Demo-Anmeldung</p>
      <a
        :href="evalItem.href"
        class="flex min-h-11 items-center gap-2 rounded-md px-2 text-label hover:bg-surface-low lg:hidden"
      >
        <BaseIcon :name="evalItem.icon" />{{ evalItem.label }}
      </a>
      <button
        type="button"
        class="flex min-h-11 w-full items-center gap-2 rounded-md px-2 text-label hover:bg-surface-low"
        @click="signOut"
      >
        <BaseIcon name="logout" />Abmelden
      </button>
    </div>
  </div>
</template>
