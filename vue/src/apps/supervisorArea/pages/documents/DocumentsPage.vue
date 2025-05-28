<template>
  <files-view
    v-if="project"
    :api-endpoint="project.rel_files"
    :visibility-options="['place', 'student']"
    accept=".pdf, .doc, .docx, .xls, .xlsx"
  >
    <template #title>
      <h3 class="text-ugent col-12 col-md-3 q-mb-lg">{{ $t('document', 9) }}</h3>
    </template>
  </files-view>
</template>

<script setup lang="ts">
import { storeToRefs } from 'pinia';

import { useStore } from '../../store.js';

import FilesView from '@/components/rel/FilesView.vue';

const { project } = storeToRefs(useStore());
</script>
