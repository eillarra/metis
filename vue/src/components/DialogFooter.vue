<template>
  <div class="bg-white">
    <q-separator />
    <div class="flex q-gutter-sm q-pa-lg ugent__footer-btns">
      <slot name="left" />
      <q-space />
      <slot />
    </div>
  </div>
</template>

<script setup lang="ts">
// No props needed as separator is always included for consistency
</script>
