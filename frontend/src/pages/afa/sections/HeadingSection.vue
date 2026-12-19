<script setup>
defineProps({ year: { type: Number, required: true } })
</script>

<template>
  <section class="min-w-0">
    <p class="text-body text-on-surface-variant">Gebäudeabschreibung · Vorbereitung, keine Steuerberatung</p>
    <h1 class="font-display text-display lg:text-display-lg">AfA-Berechnung {{ year }}</h1>
  </section>
</template>
