<template>
  <dialog-form :icon="iconStudent" :title="studentUser.name">
    <template #tabs>
      <q-tabs v-model="tab" dense shrink inline-label no-caps>
        <q-tab name="info" label="Info" :icon="iconInfo" />
        <q-tab v-if="studentForm" name="info_sheet" :label="$t('info_sheet')" :icon="iconInfoSheet" />
        <q-tab name="internships" :label="$t('internship', 9)" />
        <q-tab name="addresses" :label="$t('address', 9)" :icon="iconMap" />
        <q-tab name="remarks" :label="remarkCount" :icon="iconChat" />
      </q-tabs>
    </template>
    <template #page>
      <q-tab-panels v-model="tab" class="q-px-sm">
        <q-tab-panel name="info">
          <div class="q-gutter-xs">
            <div class="row q-col-gutter-lg q-pl-xs">
              <readonly-field
                v-if="obj.Project"
                :label="$t('project')"
                :value="obj.Project?.name"
                class="col-12 col-md"
              />
              <readonly-field :label="$t('track')" :value="obj.Track?.name || '-'" class="col-12 col-md" />
              <readonly-field :label="$t('program_block')" :value="obj.Block?.name" class="col-12 col-md" />
            </div>
            <readonly-field :label="$t('student')" :value="studentUser.name" />
            <readonly-field :label="$t('field.email')" :value="studentUser.email" />
            <q-input v-model="studentNumber" dense :label="$t('field.student_number')" type="text" />
          </div>
        </q-tab-panel>
        <q-tab-panel v-if="studentForm" name="info_sheet">
          <info-sheet-view variant="office-student" :data="obj.info_sheet ?? {}" :form="studentForm" />
        </q-tab-panel>
        <q-tab-panel name="internships"> - TODO: Show internship info </q-tab-panel>
        <q-tab-panel name="addresses">
          <address-cards :api-endpoint="studentUser.rel_addresses" in-dialog />
        </q-tab-panel>
        <q-tab-panel name="remarks">
          <remarks-view :api-endpoint="obj.rel_remarks" />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <dialog-footer v-if="tab == 'info'">
        <template #left>
          <form-btn
            @click="deleteStudent"
            :loading="deletingStudent"
            outline
            color="red"
            :label="$t('form.student.delete')"
            :disable="projectStudentsWithInternships.has(obj.id)"
          />
          <form-btn
            v-if="!obj.is_active"
            @click="makeActive(true)"
            :loading="makingActive"
            unelevated
            color="ugent"
            :label="$t('form.student.make_active')"
          />
          <form-btn
            v-else
            @click="makeActive(false)"
            :loading="makingActive"
            outline
            color="ugent"
            :label="$t('form.student.make_not_active')"
          />
        </template>
        <form-btn
          @click="saveStudentNumber"
          :loading="updatingStudent"
          unelevated
          color="primary"
          :label="$t('form.update')"
          :disable="studentNumber === (obj.number || '')"
        />
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';

import { useStore } from '../../store.js';

import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import AddressCards from '@/components/rel/AddressCards.vue';
import InfoSheetView from '@/components/rel/InfoSheetView.vue';
import RemarksView from '@/components/rel/RemarksView.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconChat, iconInfo, iconInfoSheet, iconMap, iconStudent } from '@/icons';

const { t } = useI18n();
const emit = defineEmits(['delete:obj']);

const props = defineProps<{
  obj: StudentUser;
}>();

const store = useStore();
const { education, project, projectStudentsWithInternships } = storeToRefs(store);

const studentUser = ref<StudentUser>(props.obj);
const obj = ref<Student>(props.obj.student_set.find((obj) => obj.project == project.value?.id) as Student);
const tab = ref<string>('info');
const deletingStudent = ref<boolean>(false);
const makingActive = ref<boolean>(false);
const updatingStudent = ref<boolean>(false);
const studentNumber = ref<string>(obj.value.number || '');

const studentForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.students.form || null);

const remarkCount = computed<number>(() => {
  if (!props.obj) return 0;
  return props.obj.student_set.reduce((acc, projectStudent: Student) => {
    return acc + projectStudent.remark_count;
  }, 0);
});

function makeActive(active: boolean) {
  if (makingActive.value) return;

  makingActive.value = true;
  api
    .patch(obj.value.self, {
      is_active: active,
    })
    .then(() => {
      notify.success(t('form.student.saved'));
      obj.value.is_active = active;
      store.updateObj('student', obj.value);
    })
    .finally(() => {
      makingActive.value = false;
    });
}

function saveStudentNumber() {
  if (updatingStudent.value) return;

  updatingStudent.value = true;
  api
    .patch(obj.value.self, {
      number: studentNumber.value,
    })
    .then(() => {
      notify.success(t('form.student.saved'));
      obj.value.number = studentNumber.value;
      store.updateObj('student', studentUser.value);
    })
    .catch((error) => {
      const errorMessage = error.response?.data?.detail || error.response?.data?.number?.[0] || t('form.error');
      notify.error(errorMessage);
      studentNumber.value = obj.value.number || '';
    })
    .finally(() => {
      updatingStudent.value = false;
    });
}

function deleteStudent() {
  if (deletingStudent.value) return;

  confirm(t('form.student.confirm_delete'), () => {
    deletingStudent.value = true;
    api
      .delete(obj.value.self)
      .then(() => {
        // we remove the whole student/user from the store, because the student is deleted from the project
        // when we change projects, the student might be loaded again for the other project
        store.deleteObj('student', studentUser.value);
        notify.success(t('form.student.deleted'));
        emit('delete:obj');
      })
      .finally(() => {
        deletingStudent.value = false;
      });
  });
}
</script>
