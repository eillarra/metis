<style scoped lang="scss">
.metis__info-box {
  background-color: #e9f0fa;
}
</style>

<template>
  <q-card flat square class="metis__info-box q-pa-md">
    <h6 v-if="title" class="q-mt-none q-mb-sm text-ugent">{{ title }}</h6>
    <slot />
  </q-card>
</template>

<script setup lang="ts">
defineProps<{
  title?: string;
}>();
</script>
