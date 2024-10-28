<template>
  <div class="q-mb-xl">
    <h3 class="text-ugent q-mb-lg">{{ $t('task', 9) }}</h3>

    <!-- Questioning tasks -->
    <questioning-task-box
      v-if="userIsAdmin && activeQuestionings.length"
      v-model="formResponses"
      :project="project as Project"
      :project-place="projectPlace as ProjectPlaceTiny"
      :questionings="activeQuestionings as Questioning[]"
      :responses="formResponses"
      class="q-mb-lg"
    />

    <!-- Other tasks -->
    <other-task-box class="q-mb-lg">
      <!-- Info sheet task - always visible -->
      <task-item
        icon="description"
        title="Infofiche controleren"
        cta="Bijwerken"
        @click="$router.push({ name: 'infoSheet' })"
      />

      <!-- Mentors missing task - admin only -->
      <task-item
        v-if="userIsAdmin && internshipsWithoutMentors.length"
        icon="person_add"
        :title="$t('tasks.place.internships_missing_mentors.text', { count: internshipsWithoutMentors.length })"
        :cta="$t('tasks.place.internships_missing_mentors.btn_label')"
        @click="$router.push({ name: 'planning' })"
      />

      <!-- Internships not approved task - admin only -->
      <task-item
        v-if="userIsAdmin && internshipsNotApproved.length"
        icon="pending_actions"
        :title="$t('tasks.place.internships_not_approved.text', { count: internshipsNotApproved.length })"
        :cta="$t('tasks.place.internships_not_approved.btn_label')"
        @click="$router.push({ name: 'planning' })"
      />
    </other-task-box>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';

import { useStore } from '../../store.js';

import QuestioningTaskBox from '@/components/tasks/QuestioningTaskBox.vue';
import OtherTaskBox from '@/components/tasks/OtherTaskBox.vue';
import TaskItem from '@/components/tasks/TaskItem.vue';

const { userIsAdmin, internships, project, projectPlace, activeQuestionings, formResponses } = storeToRefs(useStore());

// NEW VERSION

const internshipsWithoutMentors = computed<Internship[]>(() => {
  return (internships.value as Internship[]).filter((internship) => !internship.mentors.length);
});

const internshipsNotApproved = computed<Internship[]>(() => {
  return (internships.value as Internship[]).filter((internship) => !internship.is_approved);
});
</script>
