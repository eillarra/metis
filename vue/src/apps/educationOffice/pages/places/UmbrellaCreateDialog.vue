<template>
  <dialog-form :icon="iconUmbrella" :title="$t('umbrella_place')">
    <template #page>
      <q-stepper v-model="step" vertical flat color="ugent" animated keep-alive header-nav>
        <q-step :name="1" :title="$t('form.place.create.umbrella_what')" :icon="iconInfo" :active-icon="iconInfo">
          <div class="row no-wrap items-start q-gutter-x-sm">
            <q-icon :name="iconInfo" color="ugent" size="14px" class="q-mt-xs" />
            <span>{{ $t('form.place.create.umbrella_intro') }}</span>
          </div>
          <div v-if="umbrellaPlaces.length" class="q-mt-md">
            <div class="q-mb-xs">{{ $t('form.place.create.existing_umbrellas') }}</div>
            <ul class="q-my-none q-pl-lg">
              <li v-for="place in umbrellaPlaces" :key="place.id">{{ umbrellaLabel(place) }}</li>
            </ul>
          </div>
          <div v-else class="q-mt-md">{{ $t('form.place.create.no_umbrellas') }}</div>
          <q-stepper-navigation>
            <q-btn unelevated @click="step = 2" color="blue-1" text-color="ugent" :label="$t('form.continue')" />
          </q-stepper-navigation>
        </q-step>
        <q-step :name="2" :title="$t('form.place.create.new_umbrella')" :icon="iconAdd">
          <div class="q-gutter-sm q-mt-sm">
            <q-input v-model="obj.name" dense :label="$t('field.name')" />
            <q-input v-model="obj.code" dense :label="$t('field.code')" />
          </div>
        </q-step>
      </q-stepper>
    </template>

    <template #footer>
      <dialog-footer v-if="step == 2">
        <template #left>
          <q-btn unelevated @click="step = 1" color="blue-1" text-color="ugent" :label="$t('form.back')" />
        </template>
        <form-btn
          unelevated
          @click="createUmbrella"
          color="ugent"
          :label="$t('form.create')"
          :loading="submitting"
          :disable="!obj.name || !obj.code || submitting"
        />
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';
import type { AxiosError } from 'axios';

import { api } from '@/axios';
import { notify } from '@/notify';
import { useStore } from '../../store.js';

import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconAdd, iconInfo, iconUmbrella } from '@/icons';

const emit = defineEmits(['create:obj']);

const { t } = useI18n();
const store = useStore();
const { education, umbrellaPlaces } = storeToRefs(store);

const step = ref(1);
const submitting = ref(false);
const obj = ref<{ name: string; code: string }>({ name: '', code: '' });

// The code is redundant when it equals the name.
function umbrellaLabel(place: Place) {
  return place.code === place.name ? place.name : `${place.name} (${place.code})`;
}

async function createUmbrella() {
  if (submitting.value || !education.value || !obj.value.name || !obj.value.code) return;

  submitting.value = true;
  try {
    const { data } = await api.post<Place>(education.value.rel_places, { ...obj.value, is_umbrella: true });
    store.createObj('place', data);
    obj.value = { name: '', code: '' };
    notify.success(t('form.place.create.success'));
    emit('create:obj');
  } catch (error) {
    notify.apiError(error as AxiosError);
  } finally {
    submitting.value = false;
  }
}
</script>
