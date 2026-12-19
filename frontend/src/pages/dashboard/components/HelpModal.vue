<script setup>
import BaseIcon from '@/components/base/BaseIcon.vue'
import BaseModal from '@/components/base/BaseModal.vue'

defineProps({ item: { type: Object, required: true } })
defineEmits(['close'])

const pages = { e1: 'Zur Seite E1', e1b: 'Zur Seite E1b', afa: 'Zur Seite AfA' }
</script>

<template>
  <BaseModal :title="item.title" @close="$emit('close')">
    <section class="flex flex-col gap-1">
      <h3 class="text-title">Was ist das?</h3>
      <p class="text-body text-pretty">{{ item.help.what }}</p>
    </section>
    <section class="flex flex-col gap-1">
      <h3 class="text-title">Wofür brauchst du das?</h3>
      <p class="text-body text-pretty">{{ item.help.need }}</p>
    </section>
    <section class="flex flex-col gap-1">
      <h3 class="text-title">Wo bekommst du das?</h3>
      <ul class="flex list-disc flex-col gap-1 pl-5 text-body text-pretty">
        <li v-for="place in item.help.where" :key="place">{{ place }}</li>
      </ul>
    </section>
    <p class="flex items-start gap-2 rounded-lg bg-secondary-container p-4 text-body text-pretty text-on-secondary-container">
      <BaseIcon name="lightbulb" />
      <span class="min-w-0"><strong class="font-semibold">Tipp:</strong> {{ item.help.tip }}</span>
    </p>
    <ul class="flex flex-col" aria-label="Links">
      <li v-for="link in item.help.links" :key="link.url">
        <a
          :href="link.url"
          target="_blank"
          rel="noreferrer"
          class="inline-flex min-h-11 items-center gap-1 text-label text-primary hover:underline"
        >
          {{ link.label }}<BaseIcon name="open_in_new" :size="16" />
        </a>
      </li>
    </ul>
    <RouterLink
      v-if="item.help.page"
      :to="{ name: item.help.page }"
      class="flex min-h-11 items-center justify-center gap-1 rounded-full bg-primary px-4 text-label text-on-primary hover:bg-primary-container"
    >
      {{ pages[item.help.page] }}<BaseIcon name="chevron_right" :size="18" />
    </RouterLink>
  </BaseModal>
</template>
