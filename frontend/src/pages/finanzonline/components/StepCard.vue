<script setup>
import { computed } from 'vue'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseBadge from '@/components/base/BaseBadge.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import CopyRow from '@/components/base/CopyRow.vue'
import SavedCheckbox from '@/components/base/SavedCheckbox.vue'

const props = defineProps({ step: { type: Object, required: true }, number: { type: Number, required: true }, busy: Boolean })
defineEmits(['tick'])
const sourceName = computed(() => new URL(props.step.source).hostname.replace(/^www\./, ''))
const pages = { e1: 'E1', e1b: 'E1b' }
</script>

<template>
  <BaseCard as="li" class="flex min-w-0 flex-col gap-3 p-4">
    <label class="flex min-h-11 items-start gap-3">
      <SavedCheckbox :checked="step.done" :disabled="busy" @change="$emit('tick', $event)" />
      <span class="flex min-w-0 flex-col gap-1">
        <span class="text-title wrap-break-word" :class="{ 'text-on-surface-variant line-through': step.done }">
          {{ number }}. {{ step.title }}
        </span>
        <span class="text-label-sm wrap-anywhere text-primary">{{ step.where }}</span>
      </span>
      <BaseBadge v-if="step.done" tone="success" class="ml-auto shrink-0">erledigt</BaseBadge>
    </label>
    <template v-if="!step.done">
      <ul class="flex list-disc flex-col gap-1 pl-5 text-body">
        <li v-for="line in step.what" :key="line" class="wrap-break-word">{{ line }}</li>
      </ul>
      <BaseAlert v-if="step.missing.length" tone="warning">
        <p>Fehlt noch in der App:</p>
        <ul class="mt-1 flex flex-col gap-1">
          <li v-for="m in step.missing" :key="m.key">
            <RouterLink :to="{ name: m.form }" class="text-primary underline">
              {{ m.label }} (Seite {{ pages[m.form] }})
            </RouterLink>
          </li>
        </ul>
      </BaseAlert>
      <ul v-if="step.values.length" class="divide-y divide-outline-variant rounded-md border border-outline-variant">
        <CopyRow v-for="v in step.values" :key="v.key" :field="v" />
      </ul>
      <a :href="step.source" target="_blank" rel="noopener" class="w-fit py-1 text-label-sm text-on-surface-variant hover:underline">
        Quelle: {{ sourceName }}
      </a>
    </template>
  </BaseCard>
</template>
