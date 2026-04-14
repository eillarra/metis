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
    <other-task-box
      v-if="userIsAdmin && (!placeHasPhoneNumbers || internshipsWithoutMentors.length || internshipsNotApproved.length)"
      class="q-mb-lg"
    >
      <!-- Missing phone number task - admin only -->
      <task-item
        v-if="!placeHasPhoneNumbers"
        :icon="iconPhone"
        :title="$t('tasks.place.missing_phone_number.cta')"
        :cta="$t('tasks.place.missing_phone_number.btn_label')"
        @click="$router.push({ name: 'infoSheet' })"
      />

      <!-- Mentors missing task - admin only -->
      <task-item
        v-if="internshipsWithoutMentors.length"
        :icon="iconPeople"
        :title="$t('tasks.place.internships_missing_mentors.text', { count: internshipsWithoutMentors.length })"
        :cta="$t('tasks.place.internships_missing_mentors.btn_label')"
        @click="$router.push({ name: 'planning' })"
      />

      <!-- Internships not approved task - admin only -->
      <task-item
        v-if="internshipsNotApproved.length"
        :icon="iconResponsesPending"
        :title="$t('tasks.place.internships_not_approved.text', { count: internshipsNotApproved.length })"
        :cta="$t('tasks.place.internships_not_approved.btn_label')"
        @click="$router.push({ name: 'planning' })"
      />
    </other-task-box>

    <!-- No tasks message -->
    <no-tasks
      v-if="
        !activeQuestionings.length &&
        placeHasPhoneNumbers &&
        !internshipsWithoutMentors.length &&
        !internshipsNotApproved.length
      "
    />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';

import { useStore } from '../../store.js';

import QuestioningTaskBox from '@/components/tasks/QuestioningTaskBox.vue';
import OtherTaskBox from '@/components/tasks/OtherTaskBox.vue';
import TaskItem from '@/components/tasks/TaskItem.vue';
import NoTasks from '@/components/tasks/NoTasks.vue';

import { iconPeople, iconPhone, iconResponsesPending } from '@/icons';

const { userIsAdmin, internships, project, projectPlace, activeQuestionings, formResponses, placeHasPhoneNumbers } =
  storeToRefs(useStore());

// NEW VERSION

const internshipsWithoutMentors = computed<Internship[]>(() => {
  return (internships.value as Internship[]).filter((internship) => !internship.mentors.length);
});

const internshipsNotApproved = computed<Internship[]>(() => {
  return (internships.value as Internship[]).filter((internship) => !internship.is_approved);
});
</script>
