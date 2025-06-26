<template>
  <div v-if="page.props">
    <div class="row ugent__submenu q-mb-lg">
      <div class="menu-item q-mr-md">
        <span>{{ $t('internship', 9) }} {{ inertiaEducation?.short_name }}</span>
      </div>
      <div v-if="projects.length < 2" class="menu-item">
        <span>{{ inertiaProject?.name }}</span>
      </div>
      <q-select
        v-else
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
      >
        <template #selected-item>
          <span class="text-underline">{{ inertiaProject?.name }}</span>
        </template>
      </q-select>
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

const { projects } = storeToRefs(store);

const inertiaEducation = computed<EducationTiny | undefined>(() => page.props?.education as EducationTiny);
const inertiaProjects = computed<Project[]>(() => (page.props?.projects as Project[]) || []);
const inertiaProject = computed<Project | undefined>(() => page.props?.project as Project);
const inertiaProjectDocumentTypes = computed<ProjectDocumentType[]>(
  () => (page.props?.project_document_types as ProjectDocumentType[]) || [],
);

watch(
  [inertiaEducation, inertiaProjects, inertiaProject],
  ([education, projects, project]) => {
    if (education && projects && project) {
      store.setData(
        education,
        projects,
        (page.props?.students as Student[]) || [],
        project,
        (page.props?.project_texts as TextEntry[]) || [],
        (page.props?.internships as Internship[]) || [],
        (page.props?.questionings as Questioning[]) || [],
        inertiaProjectDocumentTypes.value,
      );
      store.init();
    }
  },
  { immediate: true },
);

const selectedProjectId = ref(inertiaProject.value?.id || 0);

watch(inertiaProject, (project) => {
  if (project?.id && project.id !== selectedProjectId.value) {
    selectedProjectId.value = project.id;
  }
});

watch(
  () => selectedProjectId.value,
  (newProjectId, oldProjectId) => {
    if (oldProjectId && newProjectId && newProjectId !== oldProjectId) {
      window.location.href = `../${newProjectId}/#${route.path}`;
    }
  },
);
</script>
