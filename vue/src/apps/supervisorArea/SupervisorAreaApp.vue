<template>
  <div>
    <div class="row ugent__submenu q-mb-lg">
      <div class="menu-item">
        <span>{{ $t('dashboard.supervised_projects') }}</span>
      </div>
      <q-select
        v-if="projects.length"
        dense
        borderless
        square
        options-dense
        v-model="selectedProjectId"
        :options="projects"
        option-value="id"
        option-label="full_name"
        emit-value
        map-options
        hide-bottom-space
        :dropdown-icon="$q.iconSet.expansionItem.icon"
        popup-content-class="q-menu__square"
        class="q-ml-md"
      >
        <template #selected-item>
          <span class="text-underline">{{ project?.full_name }}</span>
        </template>
      </q-select>
    </div>
    <router-view />
  </div>
</template>

<script setup lang="ts">
import { computed, watch } from 'vue';
import { useRoute } from 'vue-router';
import { storeToRefs } from 'pinia';
import { usePage } from '@inertiajs/vue3';

import { useStore } from './store';

const page = usePage();
const route = useRoute();
const store = useStore();

const djangoEducation = computed<Education>(() => page.props.education as Education);
const djangoPrograms = computed<Program[]>(() => page.props.programs as Program[]);
const djangoProjects = computed<Project[]>(() => page.props.projects as Project[]);

const { projects, project, selectedProjectId } = storeToRefs(store);

store.setData(djangoEducation.value, djangoPrograms.value, djangoProjects.value);

watch(
  () => selectedProjectId.value,
  (code) => {
    window.location.href = `../${code}/#${route.path}`;
  },
);
</script>
