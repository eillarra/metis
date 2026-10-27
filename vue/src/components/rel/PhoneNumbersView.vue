<template>
  <div v-if="loading" class="flex flex-center q-mt-xl">
    <q-spinner color="grey-3" size="4em" />
  </div>
  <div v-else>
    <h5 v-if="!hideTitle" class="text-body1 text-weight-regular q-mb-sm q-mt-none">
      <q-icon :name="iconPhone" class="q-mr-xs" />
      {{ $t('field.phone_number', 9) }}
    </h5>
    <readonly-field v-for="pnumber in phoneNumbers" :key="pnumber.id" :value="pnumber.number">
      <template #append>
        <q-icon @click="deletePhoneNumber(pnumber)" color="red" :name="iconDelete" size="xs" class="cursor-pointer" />
      </template>
    </readonly-field>
    <q-input
      :placeholder="$t('form.phone_number.add')"
      v-model.trim="newPhoneNumber"
      type="tel"
      dense
      class="use-default-q-btn"
    >
      <template #append>
        <q-icon @click="addPhoneNumber" :name="iconAddBox" color="ugent" size="xs" class="cursor-pointer" />
      </template>
    </q-input>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';

import ReadonlyField from '@/components/forms/ReadonlyField.vue';

import { iconAddBox, iconDelete, iconPhone } from '@/icons';

const { t } = useI18n();

const props = defineProps<{
  apiEndpoint: ApiEndpoint;
  inDialog?: boolean;
  hideTitle?: boolean;
}>();

const emit = defineEmits<{
  'update:phoneNumbers': [value: PhoneNumber[]];
}>();

const loading = ref<boolean>(true);
const phoneNumbers = ref<PhoneNumber[]>([]);
const newPhoneNumber = ref<string>('');

onMounted(() => {
  api
    .get(props.apiEndpoint)
    .then((response) => {
      phoneNumbers.value = response.data;
      emitPhoneNumbers();
    })
    .catch(() => undefined)
    .finally(() => {
      loading.value = false;
    });
});

function emitPhoneNumbers() {
  emit('update:phoneNumbers', phoneNumbers.value);
}

function addPhoneNumber() {
  api
    .post(props.apiEndpoint, {
      type: 'landline', // TODO: add type to phone number
      number: newPhoneNumber.value,
    })
    .then((response) => {
      phoneNumbers.value.push(response.data);
      emitPhoneNumbers();
      notify.success(t('form.phone_number.added'));
      reset();
    });
}

function deletePhoneNumber(pnumber: PhoneNumber) {
  if (pnumber.self) {
    confirm(t('form.phone_number.confirm_delete'), () => {
      api.delete(pnumber.self).then(() => {
        phoneNumbers.value = phoneNumbers.value.filter((phoneNumber) => phoneNumber.id !== pnumber.id);
        emitPhoneNumbers();
        notify.success(t('form.phone_number.deleted'));
        reset();
      });
    });
  }
}

function reset() {
  newPhoneNumber.value = '';
}
</script>
