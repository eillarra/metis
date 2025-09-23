<template>
  <div v-if="student && education" class="q-mb-xl">
    <div class="row q-col-gutter-sm q-mb-lg">
      <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('info_sheet') }}</h3>
    </div>
    <div class="row q-col-gutter-xl">
      <div v-if="customForm" class="col-12 col-md">
        <custom-form-dos v-model="student.info_sheet" :form-definition="customForm" />
        <div class="q-gutter-sm">
          <form-btn
            @click="save"
            :loading="saving"
            unelevated
            color="ugent"
            :label="$t('form.place.save_info_sheet')"
          />
          <form-btn
            @click="save"
            :loading="saving"
            outline
            color="ugent"
            :label="$t('form.place.save_check_info_sheet')"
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
import { useStore } from '../store.js';

import CustomFormDos from '@/components/custom_forms/CustomFormDos.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

const store = useStore();

const { t } = useI18n();
const { education, student } = storeToRefs(store);
const saving = ref<boolean>(false);

const customForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.students.form || null);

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
