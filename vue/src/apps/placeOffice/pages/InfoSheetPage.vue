<template>
  <div class="q-mb-xl">
    <div class="row q-col-gutter-sm q-mb-lg">
      <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('info_sheet') }}</h3>
    </div>
    <div v-if="place" class="row q-col-gutter-xl">
      <div v-if="customForm" class="col-12 col-md">
        <custom-form-dos v-model="place.info_sheet" :form-definition="customForm" />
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
      <div class="col-12 col-md-4">
        <address-cards :api-endpoint="place.rel_addresses" in-dialog class="q-mb-xl" />
        <phone-numbers-view :api-endpoint="place.rel_phone_numbers" in-dialog />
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
import AddressCards from '@/components/rel/AddressCards.vue';
import PhoneNumbersView from '@/components/rel/PhoneNumbersView.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

const { education, place } = storeToRefs(useStore());

const { t } = useI18n();
const saving = ref<boolean>(false);
const customForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.places.form || null);

function save() {
  if (!place.value || saving.value) return;

  saving.value = true;
  api
    .post(`${place.value.self}info_sheet/`, {
      data: place.value.info_sheet,
    })
    .then(() => {
      notify.success(t('form.place.saved'));
    })
    .finally(() => {
      saving.value = false;
    });
}
</script>
