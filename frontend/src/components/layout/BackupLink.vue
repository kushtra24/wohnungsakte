<script setup>
import { ref } from 'vue'
import { backupUrl, getBackupInfo } from '@/api/backup'
import BaseIcon from '@/components/base/BaseIcon.vue'
import { formatDateTime } from '@/utils/format'

const info = ref(null)
getBackupInfo().then((i) => (info.value = i), () => {}) // no connection: the page itself already says so
</script>

<template>
  <template v-if="info">
    <a v-if="info.allowed" :href="backupUrl" download class="flex min-h-11 items-center gap-2 rounded-md px-2 text-label hover:bg-surface-low">
      <BaseIcon name="download" />Backup herunterladen
    </a>
    <p class="px-2 pb-2 text-label-sm text-on-surface-variant">
      {{ info.last ? `Letztes Backup: ${formatDateTime(info.last)}` : 'Noch kein Backup' }}<template v-if="!info.allowed">.
      Es geht nur am Computer, auf dem die App läuft.</template>
    </p>
  </template>
</template>
