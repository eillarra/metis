<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('email_template', 9) }}</h3>
  </div>
  <email-templates-table :email-templates="emailTemplates" />
</template>

<script setup lang="ts">
import { storeToRefs } from 'pinia';

import { useStore } from '../../store.js';

import EmailTemplatesTable from './EmailTemplatesTable.vue';

const store = useStore();

const { emailTemplates } = storeToRefs(store);

store.fetchEmailTemplates();
</script>
