<script setup>
import { getDashboard } from '@/api/dashboard'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import ProfileMissing from '@/components/layout/ProfileMissing.vue'
import { useYearData } from '@/composables/useYearData'
import ChecklistSection from './sections/ChecklistSection.vue'
import DeadlineSection from './sections/DeadlineSection.vue'
import DocumentsSection from './sections/DocumentsSection.vue'
import HeadingSection from './sections/HeadingSection.vue'
import TodoSection from './sections/TodoSection.vue'
import UploadSection from './sections/UploadSection.vue'

const { year, data, error, load } = useYearData(getDashboard)
</script>

<template>
  <PageShell>
    <HeadingSection :year="year" />

    <BaseLoadState v-if="!data" :error="error" @retry="load" />
    <ProfileMissing v-else-if="data.profile_missing" />
    <template v-else>
      <DeadlineSection v-if="data.deadlines.length" :deadlines="data.deadlines" />
      <div class="grid items-stretch gap-6 lg:grid-cols-12">
        <TodoSection :documents="data.todo" class="lg:col-span-8" />
        <UploadSection :year="year" class="lg:col-span-4" />
      </div>
      <div class="grid items-start gap-6 lg:grid-cols-12">
        <ChecklistSection :items="data.items" class="lg:col-span-5" />
        <DocumentsSection :documents="data.documents" class="lg:col-span-7" />
      </div>
    </template>
  </PageShell>
</template>
