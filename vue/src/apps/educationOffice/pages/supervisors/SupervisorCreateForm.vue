<template>
  <dialog-form :icon="iconAdd" :title="$t('supervisor')">
    <template #page>
      <q-stepper v-model="step" vertical flat color="ugent" animated keep-alive header-nav>
        <q-step
          :name="1"
          :title="$t('form.supervisor.create.add_existing')"
          :icon="iconSearch"
          :active-icon="iconSearch"
        >
          {{ $t('form.supervisor.create.search') }}
          <div class="q-gutter-sm q-mt-sm">
            <api-autocomplete
              v-model="formData.user"
              clearable
              data-source="/users/"
              :mapper="userMapper"
              :label="$t('supervisor')"
            />
          </div>
          <q-stepper-navigation class="flex">
            <q-btn
              unelevated
              @click="step = 2"
              color="blue-1"
              text-color="ugent"
              :label="$t('form.skip')"
              :disable="!!formData.user"
            />
            <q-space />
            <q-btn
              unelevated
              @click="addSupervisor"
              color="ugent"
              :label="$t('form.add_to_project')"
              :disable="!formData.user"
            />
          </q-stepper-navigation>
        </q-step>
        <q-step :name="2" :title="$t('form.supervisor.create.new')" :icon="iconEmail" :active-icon="iconEmail">
          {{ $t('form.supervisor.create.create_no_welcome') }}
          <div class="q-gutter-sm q-mt-sm">
            <q-input v-model="formData.name" dense :label="$t('field.name')" type="text" />
            <q-input v-model="formData.email" dense :label="$t('field.email')" type="email" />
          </div>
        </q-step>
      </q-stepper>
    </template>
    <template #footer>
      <dialog-footer v-if="step == 2">
        <template #left>
          <q-btn unelevated @click="step = 1" color="blue-1" text-color="ugent" :label="$t('form.back')" />
        </template>
        <q-btn
          unelevated
          @click="createSupervisor"
          color="ugent"
          :label="$t('form.create')"
          :disable="!formData.name || !formData.email"
        />
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';

import { useStore } from '../../store.js';

import ApiAutocomplete from '@/components/forms/ApiAutocomplete.vue';
import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';

import { iconAdd, iconEmail, iconSearch } from '@/icons';

const emit = defineEmits(['create:obj']);

const { t } = useI18n();
const store = useStore();
const { project } = storeToRefs(store);

const step = ref(1);
const formData = ref({
  user: null as QuasarAutocompleteOption | null,
  name: null as string | null,
  email: null as string | null,
});

function userMapper(data: ApiObject[]) {
  return data.map((obj) => ({
    id: obj.id,
    name: (obj as UserTiny).name,
    caption: (obj as UserTiny).email,
  }));
}

function addSupervisor() {
  if (!project.value || !formData.value.user) return;

  const data = {
    project_id: project.value.id,
    user_id: formData.value.user.id,
  };

  api.post(project.value.rel_supervisors, data).then((res) => {
    store.createObj('supervisor', res.data);
    notify.success(t('form.supervisor.create.success'));
    emit('create:obj');
  });
}

function createSupervisor() {
  if (!project.value) return;

  api
    .get('/users/', {
      params: {
        search: formData.value.email,
      },
    })
    .then((res) => {
      if (res.data.results.length > 0) {
        formData.value.user = res.data.results[0];
        step.value = 1;
        notify.warning(t('form.contact.create.exists_warning'));
        return;
      }

      const data = {
        name: formData.value.name,
        emails: [formData.value.email],
        project_id: project.value?.id || null,
      };

      api.post(`${project.value?.rel_supervisors}invite/`, data).then((res) => {
        store.createObj('supervisor', res.data);
        notify.success(t('form.supervisor.create.success'));
        emit('create:obj');
      });
    });
}
</script>
