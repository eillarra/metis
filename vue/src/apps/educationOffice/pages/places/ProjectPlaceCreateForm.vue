<template>
  <dialog-form :icon="iconAdd" :title="$t('place')">
    <template #page>
      <q-stepper v-model="step" vertical flat color="ugent" animated keep-alive header-nav>
        <q-step :name="1" :title="$t('form.place.create.add_existing')" :icon="iconSearch" :active-icon="iconSearch">
          {{ $t('form.place.create.search') }}
          <div class="q-gutter-sm q-mt-sm">
            <api-autocomplete
              v-model="found"
              clearable
              :data-source="(education as Education).rel_places"
              :mapper="placeMapper"
              :label="$t('place')"
            />
            <discipline-select
              v-if="education && found"
              v-model="disciplines"
              multiple
              :disciplines="education.disciplines"
              :label="$t('discipline', 9)"
            />
          </div>
          <q-stepper-navigation class="flex">
            <q-btn
              unelevated
              @click="step = 2"
              color="blue-1"
              text-color="ugent"
              :label="$t('form.skip')"
              :disable="!!found"
            />
            <q-space />
            <form-btn
              unelevated
              @click="addProjectPlace"
              color="ugent"
              :label="$t('form.add_to_project')"
              :loading="submitting"
              :disable="!found || !disciplines.length || submitting"
            />
          </q-stepper-navigation>
        </q-step>
        <q-step :name="2" :title="$t('form.place.create.new')" :icon="iconAdd">
          <div class="q-gutter-sm q-mt-sm">
            <q-input v-model="obj.name" dense :label="$t('field.name')" />
            <q-input v-model="obj.code" dense :label="$t('field.code')" />
            <discipline-select
              v-if="education"
              v-model="disciplines"
              multiple
              :disciplines="education.disciplines"
              :label="$t('discipline', 9)"
            />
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
          @click="createPlace"
          color="ugent"
          :label="$t('form.add_to_project')"
          :loading="submitting"
          :disable="!obj.name || !obj.code || !disciplines.length || submitting"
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
import { notify } from '@/notify';

import { useStore } from '../../store.js';

import ApiAutocomplete from '@/components/forms/ApiAutocomplete.vue';
import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import DisciplineSelect from '@/components/forms/DisciplineSelect.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconAdd, iconSearch } from '@/icons';

const emit = defineEmits(['create:obj']);

const { t } = useI18n();
const store = useStore();
const { education, project, projectPlaces, disciplineMap } = storeToRefs(store);

const step = ref(1);
const found = ref(null);
const disciplines = ref<number[]>([]);
const obj = ref({
  name: '',
  code: '',
});
const submitting = ref(false);

function placeMapper(data: ApiObject[]) {
  return data.map((obj) => {
    const place = obj as Place;
    const type = education.value?.place_types.find((candidate) => candidate.id === place.type);

    return {
      id: place.id,
      name: place.name,
      // The API returns the place type id; the type name comes from the education.
      // Umbrella places are labelled as such, and a place without a type shows "-".
      caption: place.is_umbrella ? t('umbrella_place') : type?.name || '-',
      disable: placeIdsUsed.value.has(place.id) || Boolean(place.is_umbrella),
    };
  });
}

async function addProjectPlace() {
  if (submitting.value || !project.value || !found.value || !disciplines.value.length) {
    return;
  }

  submitting.value = true;
  try {
    const data = {
      place_id: (found.value as Place).id,
      disciplines: disciplines.value,
    };

    const res = await api.post(project.value.rel_places, data);
    res.data.Disciplines = disciplines.value.map((id: number) => disciplineMap.value.get(id));
    store.createObj('projectPlace', res.data);
    notify.success(t('form.place.create.success'));
    emit('create:obj');
  } finally {
    submitting.value = false;
  }
}

async function createPlace() {
  if (submitting.value) return;

  submitting.value = true;
  try {
    const placeRes = await api.post((education.value as Education).rel_places, obj.value);
    // Keep the education places in the store: the place dialog saves the place later and
    // must find it there, even though it was only added to the project just now.
    store.createObj('place', placeRes.data);
    const res = await api.post((project.value as Project).rel_places, {
      place_id: placeRes.data.id,
      disciplines: disciplines.value,
    });
    res.data.Disciplines = disciplines.value.map((id: number) => disciplineMap.value.get(id));
    store.createObj('projectPlace', res.data);
    notify.success(t('form.place.create.success'));
    emit('create:obj');
  } finally {
    submitting.value = false;
  }
}

/**
 * Returns a set of place IDs used by the current project.
 * @returns {Set<number>}
 */
const placeIdsUsed = computed<Set<number>>(() => {
  return projectPlaces.value.reduce((set, obj) => {
    set.add(obj.place.id);
    return set;
  }, new Set<number>());
});
</script>
