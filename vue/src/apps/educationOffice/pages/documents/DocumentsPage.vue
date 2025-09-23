<template>
  <files-view
    v-if="project"
    :api-endpoint="project.rel_files"
    :type-options="projectFileTypes"
    :visibility-options="['place', 'student']"
  >
    <template #title>
      <h3 class="text-ugent col-12 col-md-3 q-mb-lg">{{ $t('document', 9) }}</h3>
    </template>
  </files-view>
</template>

<script setup lang="ts">
import { storeToRefs } from 'pinia';

import { useStore } from '../../store.js';
import { useProjectFileTypes } from '@/composables/useProjectFileTypes';

import FilesView from '@/components/rel/FilesView.vue';

const { project } = storeToRefs(useStore());

const { projectFileTypes } = useProjectFileTypes(project, 'office');
</script>
