import { computed, ref, shallowRef } from 'vue';
import { defineStore } from 'pinia';
import { cloneDeep } from 'lodash-es';

import { api } from '@/axios';
import { tags_to_dict } from '@/utils/tags.ts';

interface ProjectOptions {
  value: number;
  label: string;
}

export const useStore = defineStore('placeOffice', () => {
  const userId = ref<number>();
  const education = ref<EducationTiny>();
  const internships = ref<Internship[]>([]);
  const projects = ref<Project[]>([]);
  const projectPlaces = ref<ProjectPlaceTiny[]>([]);
  const place = ref<Place>();
  const questionings = ref<Questioning[]>([]);
  const formResponses = shallowRef<CustomFormResponse[]>([]);

  const selectedProjectId = ref<number | null>(null);
  const availableProjects = ref<ProjectOptions[]>([]);

  function setData(
    inertiaEducation: EducationTiny,
    inertiaProjects: Project[],
    inertiaPlace: Place,
    inertiaProjectPlaces: ProjectPlaceTiny[],
    inertiaInternships: Internship[],
    inertiaQuestionings: Questioning[],
    inertiaUserId: number,
  ) {
    inertiaProjects.sort((a, b) => b.name.localeCompare(a.name));
    userId.value = inertiaUserId;
    education.value = inertiaEducation;
    place.value = inertiaPlace;
    projectPlaces.value = inertiaProjectPlaces.map((projectPlace) => ({
      ...projectPlace,
      Place: inertiaPlace,
    }));
    projects.value = inertiaProjects;
    internships.value = inertiaInternships.map((internship) => ({
      ...internship,
      // -----
      Place: inertiaPlace,
      // -----
      _tags_dict: tags_to_dict(internship.tags),
    }));
    questionings.value = inertiaQuestionings;
    availableProjects.value = inertiaProjects.map((project) => ({
      value: project.id,
      label: project.name,
    }));
    selectedProjectId.value = inertiaProjects[0]?.id || null;
  }

  async function init() {
    await fetchFormResponses();
  }

  const admins = computed<Contact[]>(() => (place.value as Place)?.contacts.filter((contact) => contact.is_admin));
  const userIsAdmin = computed<boolean>(() => admins.value?.some((contact) => contact.user.id === userId.value));

  const project = computed<Project | undefined>(() => {
    return projects.value.find((p: Project) => p.id === selectedProjectId.value);
  });

  const projectPlace = computed<ProjectPlaceTiny | undefined>(() => {
    return projectPlaces.value.find((pp: ProjectPlaceTiny) => pp.project === selectedProjectId.value);
  });

  const projectPlacePeriodIds = computed<number[]>(() => {
    return (
      projectPlace.value?.availability_set
        .filter((availability) => availability.min > 0)
        .map((availability) => {
          return availability.period;
        }) || []
    );
  });

  const activeQuestionings = computed<Questioning[]>(() => {
    const validTypes: string[] = ['custom_form', 'project_place_information'];
    return questionings.value.filter((q) => q.is_active && validTypes.includes(q.type)) ?? [];
  });

  async function fetchFormResponses() {
    if (!projectPlace.value) return;

    formResponses.value = [];

    await api.get(projectPlace.value.rel_form_responses).then((res) => {
      formResponses.value = res.data;
    });
  }

  function updateCollection(type: string, action: string, obj: ApiObject) {
    let collection: ApiObject[] = [];

    switch (type) {
      case 'internship':
        collection = internships.value as Internship[];
        break;
      default:
        break;
    }

    const idx: number = collection.findIndex((row: ApiObject) => row.id === obj.id);

    switch (action) {
      case 'update':
        Object.assign(collection[idx], cloneDeep(obj));
        break;
      default:
        break;
    }
  }

  function updateObj(type: string, obj: ApiObject) {
    updateCollection(type, 'update', obj);
  }

  return {
    setData,
    init,
    updateObj,
    fetchFormResponses,
    education,
    internships,
    project,
    projectPlace,
    place,
    questionings,
    formResponses,
    admins,
    availableProjects,
    userIsAdmin,
    activeQuestionings,
  };
});
