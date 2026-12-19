<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { useAuth } from '@/composables/useAuth'
import BackupLink from './BackupLink.vue'
import NavLink from './NavLink.vue'
import { evalItem, navItems } from './navItems'

// Panel on the right with all pages. Show it with v-if; the native dialog handles focus, Escape and the page behind it.
defineEmits(['close'])
const dialog = ref(null)
onMounted(() => dialog.value.showModal())

const router = useRouter()
const { user, logout } = useAuth()
const initials = computed(() => {
  const words = (user.value?.name ?? '').split(/[\s.@_-]+/).filter(Boolean)
  return words.slice(0, 2).map((w) => w[0].toUpperCase()).join('')
})

function signOut() {
  logout()
  router.push({ name: 'login' })
}
</script>

<template>
  <!-- a click on the dialog itself is a click on the backdrop: the content covers the rest -->
  <dialog
    ref="dialog"
    aria-label="Menü"
    class="mr-0 ml-auto h-dvh max-h-none w-72 max-w-[85vw] overflow-y-auto overscroll-contain bg-surface-lowest text-on-surface shadow-lg transition-transform duration-200 backdrop:bg-inverse-surface/60 motion-reduce:transition-none starting:translate-x-full"
    @close="$emit('close')"
    @click.self="dialog.close()"
  >
    <div class="flex min-h-full flex-col gap-4 p-4 pb-[calc(1rem+env(safe-area-inset-bottom))]">
      <div class="flex items-center gap-2">
        <span
          aria-hidden="true"
          class="flex size-11 shrink-0 items-center justify-center rounded-full bg-primary-container text-label text-on-primary-container"
        >
          {{ initials }}
        </span>
        <div class="min-w-0 flex-1">
          <p class="truncate text-title">{{ user?.name }}</p>
          <p class="text-label-sm text-on-surface-variant">Demo-Anmeldung</p>
        </div>
        <button
          type="button"
          aria-label="Menü schließen"
          class="flex size-11 shrink-0 items-center justify-center rounded-full hover:bg-surface-low"
          @click="dialog.close()"
        >
          <BaseIcon name="close" />
        </button>
      </div>
      <nav aria-label="Hauptnavigation" class="flex flex-col gap-1">
        <NavLink
          v-for="item in [...navItems, evalItem]"
          :key="item.label"
          :item="item"
          class="flex min-h-12 items-center gap-4 rounded-full px-4 text-label text-on-surface-variant hover:bg-surface-low aria-[current=page]:bg-secondary-container aria-[current=page]:text-primary"
          @click="dialog.close()"
        >
          <BaseIcon :name="item.icon" />{{ item.label }}
        </NavLink>
      </nav>
      <div class="mt-auto flex flex-col gap-1 border-t border-outline-variant pt-4">
        <BackupLink />
        <button
          type="button"
          class="flex min-h-11 w-full items-center gap-2 rounded-md px-2 text-label hover:bg-surface-low"
          @click="signOut"
        >
          <BaseIcon name="logout" />Abmelden
        </button>
      </div>
    </div>
  </dialog>
</template>
