<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h3 class="text-ugent col-12 col-md-3 q-mb-none use-default-q-btn">
      {{ $t('supervisor', 9) }}
    </h3>
  </div>
  <supervisors-table v-if="project" :supervisors="supervisors" />
</template>

<script setup lang="ts">
import { storeToRefs } from 'pinia';

import { useStore } from '../../store.js';

import SupervisorsTable from './SupervisorsTable.vue';

const store = useStore();

const { project, supervisors } = storeToRefs(store);

store.fetchSupervisors();
</script>
