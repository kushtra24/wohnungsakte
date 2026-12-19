<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BaseAlert from '@/components/base/BaseAlert.vue'
import BaseButton from '@/components/base/BaseButton.vue'
import BaseCard from '@/components/base/BaseCard.vue'
import BaseInput from '@/components/base/BaseInput.vue'
import { DEMO, useAuth } from '@/composables/useAuth'

const route = useRoute()
const router = useRouter()
const { login } = useAuth()
const name = ref(DEMO.login)
const password = ref(DEMO.password)

function submit() {
  login(name.value.trim() || DEMO.login)
  router.push(route.query.next ?? { name: 'dashboard' })
}
</script>

<template>
  <BaseCard as="section" class="flex flex-col gap-6 p-6">
    <h1 class="font-display text-display">Anmelden</h1>
    <BaseAlert>
      <strong>Demo-Login:</strong> Schreib irgendetwas hinein oder nimm die ausgefüllten Daten. Es wird nichts geprüft.
    </BaseAlert>
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <BaseInput v-model="name" label="E-Mail oder Name" autocomplete="off" />
      <BaseInput v-model="password" label="Passwort" type="password" autocomplete="off" />
      <BaseButton type="submit">Anmelden</BaseButton>
    </form>
  </BaseCard>
</template>
