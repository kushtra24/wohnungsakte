<script setup>
import AppLogo from '@/components/layout/AppLogo.vue'
import LoginForm from './sections/LoginForm.vue'
</script>

<template>
  <main class="mx-auto flex min-h-dvh max-w-md flex-col justify-center gap-6 px-4 py-8">
    <AppLogo tagline class="mx-auto h-auto w-72 max-w-full" />
    <LoginForm />
  </main>
</template>
