<template>
  <div v-if="page.props">
    <div class="row ugent__submenu q-mb-lg">
      <div class="menu-item">
        <span>{{ $t('internship', 9) }} {{ education?.short_name }}</span>
      </div>
    </div>
    <router-view />
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';
import { usePage } from '@inertiajs/vue3';

import { useStore } from './store';

const page = usePage();
const store = useStore();

const education = ref<EducationTiny | undefined>();

watch(
  () => page.props?.education,
  (educationData) => {
    if (educationData) {
      education.value = educationData as EducationTiny;
      store.setData(educationData as EducationTiny);
      store.init();
    }
  },
  { immediate: true },
);
</script>
