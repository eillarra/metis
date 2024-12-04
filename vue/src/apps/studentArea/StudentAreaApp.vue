<template>
  <div>
    <div class="row ugent__submenu q-mb-lg">
      <div class="menu-item q-mr-md">
        <span>{{ $t('internship', 9) }} {{ inertiaEducation.short_name }}</span>
      </div>
      <div v-if="projects.length < 2" class="menu-item">
        <span>{{ inertiaProject.name }}</span>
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
          <span class="text-underline">{{ inertiaProject.name }}</span>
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

const inertiaEducation = computed<EducationTiny>(() => page.props.education as EducationTiny);
const inertiaProjects = computed<Project[]>(() => page.props.projects as Project[]);
const inertiaProject = computed<Project>(() => page.props.project as Project);
const inertiaProjectDocumentTypes = computed<ProjectDocumentType[]>(
  () => page.props.project_document_types as ProjectDocumentType[],
);

store.setData(
  inertiaEducation.value,
  inertiaProjects.value,
  page.props.students as Student[],
  inertiaProject.value,
  page.props.project_texts as TextEntry[],
  page.props.internships as Internship[],
  page.props.questionings as Questioning[],
  inertiaProjectDocumentTypes.value,
);
store.init();

const selectedProjectId = ref((page.props.project as Project).id);

watch(
  () => selectedProjectId.value,
  (projectId) => {
    window.location.href = `../${projectId}/#${route.path}`;
  },
);
</script>
