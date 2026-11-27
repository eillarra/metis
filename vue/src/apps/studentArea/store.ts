import { computed, ref, shallowRef } from 'vue';
import { defineStore } from 'pinia';
import { cloneDeep } from 'lodash-es';

import { api } from '@/axios.ts';

// The bootstrap requests must fail (not hang) so the page can offer a retry.
const REQUEST_TIMEOUT = 15000;

export const useStore = defineStore('studentArea', () => {
  const education = shallowRef<EducationTiny | undefined>(undefined);
  const internships = shallowRef<Internship[]>([]);
  const signatures = shallowRef<Signature[] | undefined>(undefined);
  const students = shallowRef<Student[]>([]);
  const projects = shallowRef<Project[]>([]);
  const project = shallowRef<Project | undefined>(undefined);
  const projectDocumentTypes = shallowRef<ProjectDocumentType[]>([]);
  const projectTexts = shallowRef<TextEntry[]>([]);
  const questionings = shallowRef<Questioning[]>([]);
  const formResponses = shallowRef<CustomFormResponse[]>([]);
  const initializing = ref<boolean>(false);
  const responsesFailed = ref<boolean>(false);
  const signaturesFailed = ref<boolean>(false);
  const initFailed = computed<boolean>(() => responsesFailed.value || signaturesFailed.value);

  const activeQuestionings = computed<Questioning[]>(() => {
    const validTypes: string[] = ['custom_form', 'student_information', 'student_tops'];
    return questionings.value.filter((q) => q.is_active && validTypes.includes(q.type)) ?? [];
  });

  const student = computed<Student | undefined>(() => {
    // If user has multiple blocks for the same project, return the first one by block position
    // Backend already orders students by block__position
    return students.value.find((s) => s.Project?.id === project.value?.id) ?? undefined;
  });

  const textsToSign = computed<TextEntry[]>(() => {
    const configuredTypes = education.value?.configuration.project_text_types ?? [];
    return configuredTypes
      .filter((textType) => textType.signature_required)
      .flatMap((textType) => {
        const text = projectTexts.value.find((pText) => pText.code === textType.code);
        return text ? [text] : [];
      });
  });

  const allSigned = computed<boolean | undefined>(() => {
    if (!signatures.value) return undefined;
    return textsToSign.value.every((text) => signatures.value?.find((s) => s.object_id === text.id));
  });

  async function init() {
    if (initializing.value) return;

    initializing.value = true;

    // Both calls handle their own errors, so one failing source cannot keep
    // the other, and with it the tasks page, from loading.
    try {
      await Promise.all([fetchFormResponses(), fetchSignatures()]);
    } finally {
      initializing.value = false;
    }
  }

  async function fetchFormResponses() {
    if (!student.value) {
      responsesFailed.value = true;
      return;
    }

    try {
      const res = await api.get(student.value.rel_form_responses, { timeout: REQUEST_TIMEOUT });
      formResponses.value = res.data;
      responsesFailed.value = false;
    } catch (error) {
      responsesFailed.value = true;
      console.error('Failed to load the form responses', error);
    }
  }

  async function fetchSignatures() {
    try {
      const res = await api.get('/user/student/signatures/', { timeout: REQUEST_TIMEOUT });
      signatures.value = res.data;
      signaturesFailed.value = false;
    } catch (error) {
      signaturesFailed.value = true;
      console.error('Failed to load the signatures', error);
    }
  }

  function setData(
    inertiaEducation: EducationTiny,
    inertiaProjects: Project[],
    inertiaStudents: Student[],
    inertiaProject: Project,
    inertiaProjectTexts: TextEntry[],
    inertiaInternships: Internship[],
    inertiaQuestionings: Questioning[],
    inertiaProjectDocumentTypes: ProjectDocumentType[],
  ) {
    education.value = inertiaEducation;
    students.value = inertiaStudents;
    projects.value = inertiaProjects.sort((a, b) => b.name.localeCompare(a.name));
    project.value = inertiaProject;
    projectTexts.value = inertiaProjectTexts;
    internships.value = inertiaInternships;
    questionings.value = inertiaQuestionings;
    projectDocumentTypes.value = inertiaProjectDocumentTypes;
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
    init,
    setData,
    fetchFormResponses,
    fetchSignatures,
    updateObj,
    education,
    internships,
    projects,
    project,
    projectDocumentTypes,
    projectTexts,
    student,
    students,
    signatures,
    textsToSign,
    activeQuestionings,
    allSigned,
    formResponses,
    initializing,
    initFailed,
    responsesFailed,
  };
});
