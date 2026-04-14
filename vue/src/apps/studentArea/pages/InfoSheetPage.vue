<template>
  <div v-if="student && education" class="q-mb-xl">
    <div class="row q-col-gutter-sm q-mb-lg">
      <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('info_sheet') }}</h3>
    </div>

    <!-- Active questioning banner -->
    <q-list v-if="activeQuestioning" bordered class="q-mb-xl">
      <q-item class="q-py-md bg-grey-1">
        <q-item-section avatar>
          <q-avatar>
            <q-icon :name="iconInfoSheet" size="sm" />
          </q-avatar>
        </q-item-section>
        <q-item-section>
          <q-item-label class="text-weight-bold">
            {{ $t('form.please_review_and_update') }}
          </q-item-label>
          <q-item-label caption class="text-ugent">
            Deadline: <strong>{{ formatDate(activeQuestioning.end_at, 'dddd, YYYY-MM-DD HH:mm') }}</strong>
          </q-item-label>
        </q-item-section>
      </q-item>
    </q-list>

    <div class="row q-col-gutter-xl">
      <div v-if="customForm" class="col-12 col-md">
        <embedded-form
          v-model="student.info_sheet"
          :form-definition="customForm"
          @update:is-valid="formIsValid = $event"
        />
        <div class="q-gutter-sm">
          <form-btn
            @click="save"
            :loading="saving"
            :disable="!formIsValid"
            unelevated
            color="ugent"
            :label="activeQuestioning ? $t('form.student.save_confirm_info_sheet') : $t('form.student.save_info_sheet')"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios.ts';
import { notify } from '@/notify';
import { formatDate } from '@/utils/dates';
import { useStore } from '../store.js';

import EmbeddedForm from '@/components/custom_forms/EmbeddedForm.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconInfoSheet } from '@/icons';

const store = useStore();

const { t } = useI18n();
const { education, student, activeQuestionings } = storeToRefs(store);
const saving = ref<boolean>(false);
const formIsValid = ref<boolean>(true);

const customForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.students.form || null);

const activeQuestioning = computed<Questioning | undefined>(() => {
  return activeQuestionings.value.find((q: Questioning) => q.type === 'student_information');
});

function save() {
  if (!student.value || saving.value) return;

  saving.value = true;
  api
    .post(`${student.value.self}info_sheet/`, {
      data: student.value.info_sheet,
    })
    .then(() => {
      notify.success(t('form.student.saved'));
      store.fetchFormResponses();
    })
    .finally(() => {
      saving.value = false;
    });
}
</script>
