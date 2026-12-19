<script setup>
import { getAfa } from '@/api/afa'
import BaseLoadState from '@/components/base/BaseLoadState.vue'
import PageShell from '@/components/layout/PageShell.vue'
import ProfileMissing from '@/components/layout/ProfileMissing.vue'
import { useYearData } from '@/composables/useYearData'
import CostsSection from './sections/CostsSection.vue'
import HeadingSection from './sections/HeadingSection.vue'
import NoticesSection from './sections/NoticesSection.vue'
import PlanSection from './sections/PlanSection.vue'
import RulesSection from './sections/RulesSection.vue'
import SummarySection from './sections/SummarySection.vue'

const { year, data, error, load } = useYearData(getAfa)
</script>

<template>
  <PageShell>
    <HeadingSection :year="year" />
    <BaseLoadState v-if="!data" :error="error" @retry="load" />
    <ProfileMissing v-else-if="data.profile_missing" />
    <div v-else class="grid items-start gap-6 lg:grid-cols-12">
      <div class="flex min-w-0 flex-col gap-6 lg:col-span-7">
        <SummarySection v-if="data.result" :result="data.result" :year="data.year" />
        <NoticesSection :missing="data.missing" :warnings="data.warnings" :price-docs="data.price_docs" />
        <CostsSection v-if="data.result" :result="data.result" />
      </div>
      <div class="flex min-w-0 flex-col gap-6 lg:col-span-5">
        <PlanSection v-if="data.result" :plan="data.result.plan" :year="data.year" />
        <RulesSection :rules="data.rules" />
      </div>
    </div>
  </PageShell>
</template>
