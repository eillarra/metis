<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('field.email', 9) }}</h3>
  </div>
  <emails-view :emails="emails" :loading="isLoading" @resent="store.fetchEmails()" />
</template>

<script setup lang="ts">
import { storeToRefs } from 'pinia';

import { useStore } from '../../store.js';

import EmailsView from '@/components/emails/EmailsView.vue';

const store = useStore();

const { emails, isLoading } = storeToRefs(store);

store.fetchEmails();
</script>
