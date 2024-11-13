<template>
  <div class="q-mb-xl">
    <div class="row q-col-gutter-sm q-mb-lg">
      <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('info_sheet') }}</h3>
    </div>
    <div v-if="place" class="row q-col-gutter-xl">
      <div v-if="customForm" class="col-12 col-md">
        <custom-form-dos v-model="place.data" :form-definition="customForm" />
        <q-btn @click="save" unelevated color="ugent" :label="$t('form.place.save_info_sheet')" />
      </div>
      <div class="col-12 col-md-4">
        <address-cards :api-endpoint="place.rel_addresses" in-dialog class="q-mb-xl" />
        <phone-numbers-view :api-endpoint="place.rel_phone_numbers" in-dialog />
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
import AddressCards from '@/components/rel/AddressCards.vue';
import PhoneNumbersView from '@/components/rel/PhoneNumbersView.vue';

const { education, place } = storeToRefs(useStore());

const { t } = useI18n();
const customForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.places.form || null);

function save() {
  if (!place.value) return;

  api
    .patch(place.value.self, {
      data: place.value.data,
    })
    .then(() => {
      notify.success(t('form.place.saved'));
    });
}
</script>
