<template>
  <div v-if="student && education" class="q-mb-xl">
    <div class="row q-col-gutter-sm q-mb-lg">
      <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('info_sheet') }}</h3>
    </div>
    <div class="row q-col-gutter-xl">
      <div v-if="customForm" class="col-12 col-md">
        <custom-form-dos v-model="student.info_sheet" :form-definition="customForm" />
        <div class="q-gutter-sm">
          <q-btn @click="save" unelevated color="ugent" :label="$t('form.place.save_info_sheet')" />
          <q-btn @click="save" outline color="ugent" :label="$t('form.place.save_check_info_sheet')" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios.ts';
import { notify } from '@/notify';
import { useStore } from '../store.js';

import CustomFormDos from '@/components/custom_forms/CustomFormDos.vue';

const store = useStore();

const { t } = useI18n();
const { education, student } = storeToRefs(store);

const customForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.students.form || null);

function save() {
  if (!student.value) return;

  api
    .post(`${student.value.self}info_sheet/`, {
      data: student.value.info_sheet,
    })
    .then(() => {
      notify.success(t('form.student.saved'));
      store.fetchFormResponses();
    });
}
</script>
