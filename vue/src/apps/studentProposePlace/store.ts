import { ref } from 'vue';
import { defineStore } from 'pinia';
import { cloneDeep } from 'lodash-es';

import { api } from '@/axios.ts';

export const useStore = defineStore('studentProposePlace', () => {
  const education = ref<EducationTiny>();
  const internships = ref<Internship[]>([]);

  async function init() {
    await fetchInternships();
  }

  function setData(djangoEducation: EducationTiny) {
    education.value = djangoEducation;
  }

  function updateInternship(obj: Internship) {
    const idx: number = internships.value.findIndex((row: Internship) => row.id === obj.id);
    Object.assign(internships.value[idx], cloneDeep(obj));
  }

  function fetchInternships() {
    const params: Record<string, string> = {};
    if (education.value?.code) {
      params.education = education.value.code;
    }
    api.get('/user/student/preplanned-internships/', { params }).then((res) => {
      internships.value = res.data;
    });
  }

  return {
    init,
    setData,
    updateInternship,
    fetchInternships,
    education,
    internships,
  };
});
