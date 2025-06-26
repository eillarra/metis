<template>
  <div v-if="page.props">
    <div class="row ugent__submenu q-mb-lg">
      <div v-if="djangoEducations.length < 2" class="menu-item">
        <span>Stagebureau {{ djangoEducation?.short_name }}</span>
      </div>
      <q-select
        v-else
        dense
        borderless
        square
        options-dense
        v-model="selectedEducationId"
        :options="djangoEducations"
        option-value="code"
        option-label="short_name"
        emit-value
        map-options
        hide-bottom-space
        :dropdown-icon="$q.iconSet.expansionItem.icon"
        popup-content-class="q-menu__square"
      >
        <template #selected-item>
          <span class="text-underline">Stagebureau {{ djangoEducation?.short_name }}</span>
        </template>
      </q-select>
      <q-select
        v-if="projects.length"
        dense
        borderless
        square
        options-dense
        v-model="selectedProjectId"
        :options="projects"
        option-value="id"
        option-label="name"
        emit-value
        map-options
        hide-bottom-space
        :dropdown-icon="$q.iconSet.expansionItem.icon"
        popup-content-class="q-menu__square"
        class="q-ml-md"
      >
        <template #selected-item>
          <span class="text-underline">{{ project?.name }}</span>
        </template>
      </q-select>
      <q-space />
      <!--<q-tabs class="ugent__submenu">
        <q-tab label="Dashboard" />
      </q-tabs>-->
    </div>
    <router-view />
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import { storeToRefs } from 'pinia';
import { usePage } from '@inertiajs/vue3';

import { useStore } from './store';

const page = usePage();
const route = useRoute();
const store = useStore();

const djangoEducations = computed<EducationTiny[]>(() => (page.props?.educations as EducationTiny[]) || []);
const djangoEducation = computed<Education | undefined>(() => page.props?.education as Education);
const djangoPrograms = computed<Program[]>(() => (page.props?.programs as Program[]) || []);
const djangoProjects = computed<Project[]>(() => (page.props?.projects as Project[]) || []);

const { projects, project, selectedProjectId } = storeToRefs(store);

watch(
  [djangoEducation, djangoPrograms, djangoProjects],
  ([education, programs, projects]) => {
    if (education && programs && projects) {
      store.setData(education, programs, projects);
    }
  },
  { immediate: true },
);

const selectedEducationId = ref(djangoEducation.value?.id || 0);

watch(djangoEducation, (education) => {
  if (education?.id && education.id !== selectedEducationId.value) {
    selectedEducationId.value = education.id;
  }
});

watch(
  () => selectedEducationId.value,
  (newCode, oldCode) => {
    // Only navigate if the user actually changed the selection, not during initial setup
    if (oldCode && newCode && newCode !== oldCode) {
      window.location.href = `../${newCode}/#${route.path}`;
    }
  },
);
</script>
