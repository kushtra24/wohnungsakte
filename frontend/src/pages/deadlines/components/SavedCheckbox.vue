<script setup>
// Shows what is saved: it only changes once the parent has the server's answer.
const props = defineProps({ checked: { type: Boolean, required: true } })
const emit = defineEmits(['change'])

function change(event) {
  event.target.checked = props.checked
  emit('change', !props.checked)
}
</script>

<template>
  <input type="checkbox" class="mt-0.5 size-5 shrink-0 accent-primary" :checked="checked" @change="change" />
</template>
