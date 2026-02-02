<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('email_plan', 9) }}</h3>
  </div>
  <email-plans-table />
</template>

<script setup lang="ts">
import EmailPlansTable from './EmailPlansTable.vue';
</script>
