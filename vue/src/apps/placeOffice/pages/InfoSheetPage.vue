<template>
  <div class="q-mb-xl">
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

    <div v-if="place" class="row q-col-gutter-xl">
      <div class="col-12 col-md">
        <embedded-form
          v-if="customForm"
          v-model="place.info_sheet"
          :form-definition="customForm"
          @update:is-valid="formIsValid = $event"
        />
        <phone-numbers-view
          :api-endpoint="place.rel_phone_numbers"
          in-dialog
          @update:phone-numbers="setPhoneNumbers"
          class="q-mb-md"
        />
        <div v-if="customForm" class="q-gutter-sm">
          <p v-if="!hasPhoneNumbers" class="text-negative q-mb-md text-caption">
            {{ $t('form.phone_number.required_for_info_sheet') }}
          </p>
          <p v-if="!hasAddresses" class="text-negative q-mb-md text-caption">
            {{ $t('form.address.required_for_info_sheet') }}
          </p>
          <form-btn
            @click="save"
            :loading="saving"
            :disable="!formIsValid || !hasPhoneNumbers || !hasAddresses"
            unelevated
            color="ugent"
            :label="activeQuestioning ? $t('form.place.save_confirm_info_sheet') : $t('form.place.save_info_sheet')"
          />
        </div>
      </div>
      <div class="col-12 col-md-4">
        <address-cards :api-endpoint="place.rel_addresses" in-dialog @update:addresses="setAddresses" class="q-mb-md" />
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
import AddressCards from '@/components/rel/AddressCards.vue';
import PhoneNumbersView from '@/components/rel/PhoneNumbersView.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconInfoSheet } from '@/icons';

const { education, place, activeQuestionings } = storeToRefs(useStore());

const { t } = useI18n();
const saving = ref<boolean>(false);
const formIsValid = ref<boolean>(true);
const hasPhoneNumbers = ref<boolean>((place.value?.phone_numbers?.length ?? 0) > 0);
const hasAddresses = ref<boolean>((place.value?.addresses?.length ?? 0) > 0);
const customForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.places.form || null);

const activeQuestioning = computed<Questioning | undefined>(() => {
  return activeQuestionings.value.find((q: Questioning) => q.type === 'project_place_information');
});

function setPhoneNumbers(phoneNumbers: PhoneNumber[]) {
  if (!place.value) return;

  place.value.phone_numbers = phoneNumbers;
  hasPhoneNumbers.value = phoneNumbers.length > 0;
}

function setAddresses(addresses: Address[]) {
  if (!place.value) return;

  place.value.addresses = addresses;
  hasAddresses.value = addresses.length > 0;
}

function save() {
  if (!place.value || saving.value || !formIsValid.value || !hasPhoneNumbers.value || !hasAddresses.value) return;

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
