<template>
  <div v-if="page.props">
    <div class="row ugent__submenu q-mb-lg">
      <div v-if="places.length == 1" class="menu-item">
        <span>Stageplaats {{ places[0].name }}</span>
      </div>
      <q-select
        v-else
        dense
        borderless
        square
        options-dense
        v-model="selectedPlaceId"
        :options="places"
        option-value="id"
        option-label="name"
        emit-value
        map-options
        hide-bottom-space
        :dropdown-icon="$q.iconSet.expansionItem.icon"
        popup-content-class="q-menu__square"
      >
        <template #selected-item>
          <span class="text-underline">Stageplaats {{ inertiaEducation?.short_name }}: {{ inertiaPlace?.name }}</span>
        </template>
      </q-select>
      <div v-if="projects.length < 2" class="menu-item q-ml-md">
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
        class="q-ml-md"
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
const inertiaPlace = computed<Place | undefined>(() => page.props?.place as Place);
const inertiaProject = computed<Project | null>(() => page.props?.project as Project | null);
const inertiaProjects = computed<Project[]>(() => (page.props?.projects as Project[]) || []);
const inertiaContactPlaces = computed<ContactPlace[]>(() => (page.props?.contact_places as ContactPlace[]) || []);
const inertiaProjectPlaces = computed<ProjectPlaceTiny[]>(
  () => (page.props?.project_places as ProjectPlaceTiny[]) || [],
);
const inertiaInternships = computed<Internship[]>(() => (page.props?.internships as Internship[]) || []);
const inertiaQuestionings = computed<Questioning[]>(() => (page.props?.questionings as Questioning[]) || []);
const inertiaDjangoUser = computed<DjangoAuthenticatedUser | undefined>(
  () => page.props?.django_user as DjangoAuthenticatedUser,
);

const selectedPlaceId = ref<number>(inertiaPlace.value?.id || 0);
const selectedProjectId = ref(inertiaProject.value?.id || 0);
const places = computed<ContactPlace[]>(() => inertiaContactPlaces.value);

watch(inertiaPlace, (place) => {
  if (place?.id && place.id !== selectedPlaceId.value) {
    selectedPlaceId.value = place.id;
  }
});

watch(inertiaProject, (project) => {
  if (project?.id && project.id !== selectedProjectId.value) {
    selectedProjectId.value = project.id;
  }
});

watch(
  [
    inertiaEducation,
    inertiaPlace,
    inertiaProject,
    inertiaProjects,
    inertiaProjectPlaces,
    inertiaInternships,
    inertiaQuestionings,
    inertiaDjangoUser,
  ],
  ([education, place, project, projects, projectPlaces, internships, questionings, djangoUser]) => {
    if (education && place && projects && projectPlaces && internships && questionings && djangoUser) {
      if (project) {
        store.setData(education, projects, place, projectPlaces, internships, questionings, djangoUser.id);
        store.init();
      }
    }
  },
  { immediate: true },
);

watch(
  () => selectedPlaceId.value,
  (newId, oldId) => {
    if (oldId && newId && newId !== oldId) {
      window.location.href = `../../${newId}/#${route.path}`;
    }
  },
);

watch(
  () => selectedProjectId.value,
  (newProjectId, oldProjectId) => {
    if (oldProjectId && newProjectId && newProjectId !== oldProjectId) {
      window.location.href = `../${newProjectId}/#${route.path}`;
    }
  },
);
</script>
