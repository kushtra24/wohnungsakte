<script setup>
defineProps({ counts: { type: Object, required: true } })
</script>

<template>
  <section class="flex min-w-0 flex-col gap-1">
    <p class="text-body text-on-surface-variant tabular-nums">
      {{ counts.all }} Fotos · {{ counts.documents }} Dokumente · {{ counts.open }} offen
    </p>
    <h1 class="font-display text-display lg:text-display-lg">Fotos beschriften</h1>
    <p class="max-w-prose text-body text-pretty text-on-surface-variant">
      Wähle für jedes Foto den Dokumenttyp. Damit misst du, wie oft die KI richtig liegt. Aufeinanderfolgende Fotos mit
      demselben Typ werden ein Dokument.
    </p>
  </section>
</template>
