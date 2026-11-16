<template>
  <full-dialog :icon="iconPlace" :title="obj.place.name">
    <template #menu>
      <q-list :dense="$q.screen.gt.sm" class="q-mt-xs">
        <q-item-label header>{{ $t('place') }}</q-item-label>
        <q-item clickable @click="tab = 'info'" :active="tab == 'info'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconInfo" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>Info</q-item-section>
        </q-item>
        <q-item clickable @click="tab = 'contacts'" :active="tab == 'contacts'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconContacts" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('contact', 9) }}</q-item-section>
        </q-item>
        <q-item
          v-if="obj.self"
          clickable
          @click="tab = 'availability'"
          :active="tab == 'availability'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconNumbers" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('availability') }}</q-item-section>
        </q-item>
        <q-item
          v-if="customForm"
          clickable
          @click="tab = 'info_sheet'"
          :active="tab == 'info_sheet'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconInfoSheet" size="xs" />
          </q-item-section>
          <q-item-section>{{ $t('info_sheet') }}</q-item-section>
        </q-item>
        <q-item clickable @click="tab = 'documents'" :active="tab == 'documents'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconFiles" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('document', 9) }}</q-item-section>
        </q-item>
        <q-item-label header>{{ $t('other') }}</q-item-label>
        <q-item clickable @click="tab = 'remarks'" :active="tab == 'remarks'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="hasRemarks ? iconChatBadge : iconChat" size="xs" />
          </q-item-section>
          <q-item-section>{{ $t('remark', 9) }}</q-item-section>
        </q-item>
        <q-item-label header>Logs</q-item-label>
        <q-item clickable @click="tab = 'emails'" :active="tab == 'emails'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconEmails" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('field.email', 9) }}</q-item-section>
        </q-item>
      </q-list>
    </template>
    <template #page>
      <q-tab-panels v-model="tab" class="q-pb-lg">
        <q-tab-panel name="info">
          <div class="row q-col-gutter-xl">
            <div class="col-12 col-md-8">
              <div class="q-gutter-sm">
                <readonly-field v-if="obj.self" :value="project?.name || ''" :label="$t('project')" />
                <q-input v-model="obj.place.name" dense :label="$t('field.name')" />
                <q-input v-model="obj.place.code" dense :label="$t('field.code')" />
                <discipline-select
                  v-if="education && obj.self"
                  v-model="obj.disciplines"
                  multiple
                  :disciplines="education.disciplines"
                  :label="$t('discipline', 9)"
                />
                <place-option-select
                  v-if="education && education.place_locations.length"
                  v-model="obj.place.location"
                  :place-types="education.place_locations"
                  :label="$t('place_location')"
                />
                <place-option-select
                  v-if="education && education.place_types.length"
                  v-model="obj.place.type"
                  :place-types="education.place_types"
                  :label="$t('place_type')"
                />
                <q-select
                  v-model="obj.place.default_language"
                  dense
                  :label="$t('language')"
                  :options="languageOptions"
                  options-dense
                  emit-value
                  map-options
                />
              </div>
            </div>
            <div class="col-12 col-md">
              <place-box :place="obj.place" :show-name="false" :title="$t('contact')" />
              <info-box v-if="obj.place.parent_name" class="q-mt-sm">
                <div class="row no-wrap items-start q-gutter-x-sm">
                  <q-icon :name="iconInfo" color="ugent" size="14px" class="q-mt-xs" />
                  <p class="q-mb-none">
                    {{ $t('form.place.belongs_to_umbrella') }}: <strong>{{ obj.place.parent_name }}</strong>
                  </p>
                </div>
              </info-box>
              <info-box data-test="flag-box" class="q-mt-sm" :class="{ 'bg-orange-1': obj.place.is_flagged }">
                <div class="row no-wrap items-center q-gutter-x-sm">
                  <q-icon
                    :name="obj.place.is_flagged ? iconFlag : iconFlagOutline"
                    :color="obj.place.is_flagged ? 'orange' : 'ugent'"
                    size="14px"
                  />
                  <span class="col">
                    {{ obj.place.is_flagged ? $t('form.place.problematic_place') : $t('form.place.valid_place') }}
                  </span>
                  <q-toggle v-model="obj.place.is_flagged" color="orange" dense />
                </div>
              </info-box>
            </div>
          </div>
        </q-tab-panel>
        <q-tab-panel v-if="obj.self" name="availability">
          <div v-for="period in project?.periods" :key="period.id" class="row q-col-gutter-md">
            <div class="col-12 col-md-6">
              {{ period.ProgramInternship?.Block?.name }} / {{ period.ProgramInternship?.name }}<br />
              {{ period.start_date }} - {{ period.end_date }}
            </div>
            <q-input
              v-model.number="availability[String(period.id)].min"
              dense
              label="min"
              type="number"
              class="col-6 col-md-3"
            />
            <q-input
              v-model.number="availability[String(period.id)].max"
              dense
              label="max"
              type="number"
              class="col-6 col-md-3"
            />
          </div>
        </q-tab-panel>
        <q-tab-panel name="contacts">
          <place-contacts :obj="obj" />
          <!-- Without an info sheet there is no other place for the address and phone tools. -->
          <template v-if="!customForm">
            <address-cards :api-endpoint="obj.place.rel_addresses" in-dialog class="q-mt-xl" />
            <phone-numbers-view :api-endpoint="obj.place.rel_phone_numbers" in-dialog class="q-mt-xl" />
          </template>
        </q-tab-panel>
        <q-tab-panel v-if="customForm" name="info_sheet">
          <div class="row q-col-gutter-lg q-mb-none">
            <h4 class="col-12 col-md-6 q-mt-none q-mb-lg">
              {{ $t('info_sheet') }}
            </h4>
          </div>
          <div class="row q-col-gutter-xl">
            <div class="col-12 col-md">
              <info-sheet-view :data="obj.place.info_sheet ?? {}" :form="customForm" />
            </div>
            <div class="col-12 col-md-4 order-first order-md-last">
              <address-cards :api-endpoint="obj.place.rel_addresses" in-dialog class="q-mb-xl" />
              <phone-numbers-view :api-endpoint="obj.place.rel_phone_numbers" in-dialog class="q-mb-xl" />
            </div>
          </div>
        </q-tab-panel>
        <q-tab-panel name="remarks">
          <remarks-view :api-endpoint="obj.place.rel_remarks" :visibility-options="['student']" />
        </q-tab-panel>
        <q-tab-panel name="documents">
          <files-view
            :api-endpoint="obj.place.rel_files"
            :type-options="placeFileTypes"
            :visibility-options="['place', 'student']"
          />
        </q-tab-panel>
        <q-tab-panel name="emails">
          <div class="row q-col-gutter-lg q-mb-none">
            <h4 class="col-12 col-md-6 q-mt-none q-mb-lg">
              {{ $t('field.email', 9) }}
            </h4>
          </div>
          <emails-view :emails="emails" :tags="[`place.id:${obj.place.id}`]" in-dialog />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <dialog-footer v-if="['info'].includes(tab)">
        <template #left>
          <form-btn
            @click="deletePlace"
            :loading="deletingPlace"
            outline
            color="red"
            :label="$t('form.place.delete')"
            :disable="!obj.self || projectPlacesWithInternships.has(obj.id)"
          />
        </template>
        <form-btn
          @click="save"
          :loading="savingPlace"
          unelevated
          color="ugent"
          :label="$t('form.place.save')"
          :disable="!obj.place.name || !obj.place.code || !obj.disciplines.length"
        />
      </dialog-footer>
      <dialog-footer v-else-if="tab == 'availability'">
        <form-btn
          @click="updateAvailability"
          :loading="updatingAvailability"
          unelevated
          color="ugent"
          :label="$t('form.update')"
        />
      </dialog-footer>
    </template>
  </full-dialog>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';
import type { AxiosError } from 'axios';

import { api } from '@/axios.ts';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { usePlaceFileTypes } from '@/composables/usePlaceFileTypes.ts';
import { useStore } from '../../store.js';

import FullDialog from '@/components/FullDialog.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import InfoSheetView from '@/components/rel/InfoSheetView.vue';
import EmailsView from '@/components/emails/EmailsView.vue';
import InfoBox from '@/components/InfoBox.vue';
import DisciplineSelect from '@/components/forms/DisciplineSelect.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import AddressCards from '@/components/rel/AddressCards.vue';
import FilesView from '@/components/rel/FilesView.vue';
import PhoneNumbersView from '@/components/rel/PhoneNumbersView.vue';
import RemarksView from '@/components/rel/RemarksView.vue';
import PlaceContacts from './PlaceContacts.vue';
import PlaceBox from '@/components/PlaceBox.vue';
import PlaceOptionSelect from '../../components/PlaceOptionSelect.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import {
  iconChat,
  iconChatBadge,
  iconContacts,
  iconEmails,
  iconFiles,
  iconFlag,
  iconFlagOutline,
  iconInfo,
  iconInfoSheet,
  iconNumbers,
  iconPlace,
} from '@/icons';

const emit = defineEmits(['delete:obj']);

const props = defineProps<{
  obj: ProjectPlace;
}>();

const { t } = useI18n();
const store = useStore();
const { education, emails, project, projectPlacesWithInternships, disciplineMap } = storeToRefs(store);
const { placeFileTypes } = usePlaceFileTypes(project);

const tab = ref('info');
const obj = ref<ProjectPlace>(props.obj);
const savingPlace = ref<boolean>(false);
const deletingPlace = ref<boolean>(false);
const updatingAvailability = ref<boolean>(false);

const hasRemarks = computed<boolean>(() => (Number(obj.value.place._tags_dict?.['remarks.count']) || 0) > 0);
const customForm = computed<CustomFormDefinition | null>(() => education.value?.configuration.places.form || null);

// ----- CHECK BELOW HERE -----

const availability = ref<Record<string, { min: number; max: number }>>(
  reformatAvailability(obj.value.availability_set, project.value),
);

const languageOptions = computed<QuasarSelectOption[]>(() => {
  return [
    { value: 'nl', label: 'Nederlands' },
    { value: 'en', label: 'English' },
  ];
});

function syncProjectPlaceInfo(data: ProjectPlace) {
  data.Disciplines = data.disciplines.map((id: number) => disciplineMap.value.get(id)) as Discipline[];
  data.place.Type = education.value?.place_types.find((type) => type.id === data.place.type) as PlaceType;
  obj.value = data;
  store.updateObj('projectPlace', obj.value);
}

function save() {
  if (savingPlace.value) return;

  savingPlace.value = true;
  api
    .put(obj.value.place.self, {
      ...obj.value.place,
    })
    .then(({ data }) => {
      // The umbrella member rows read the education place, so update it here as well; a
      // rename or a new location must show up without reloading the places list.
      store.updateObj('place', data);
      if (obj.value.self) {
        return api
          .put(obj.value.self, {
            ...obj.value,
            place_id: obj.value.place.id,
          })
          .then((res) => {
            syncProjectPlaceInfo(res.data);
            notify.success(t('form.place.saved'));
          });
      }
      notify.success(t('form.place.saved'));
    })
    .catch((error) => notify.apiError(error as AxiosError))
    .finally(() => {
      savingPlace.value = false;
    });
}

function updateAvailability() {
  if (updatingAvailability.value) return;

  updatingAvailability.value = true;
  const data = Object.keys(availability.value).map((key) => ({
    period: +key,
    min: availability.value[key].min,
    max: availability.value[key].max,
  }));

  api
    .put(`${obj.value.self}availability/`, data)
    .then((res) => {
      syncProjectPlaceInfo(res.data);
      notify.success(t('form.place.saved'));
    })
    .finally(() => {
      updatingAvailability.value = false;
    });
}

function deletePlace() {
  if (deletingPlace.value) return;

  confirm(t('form.place.confirm_delete'), () => {
    deletingPlace.value = true;
    api
      .delete(obj.value.self)
      .then(() => {
        store.deleteObj('projectPlace', obj.value);
        notify.success(t('form.place.deleted'));
        emit('delete:obj');
      })
      .finally(() => {
        deletingPlace.value = false;
      });
  });
}

function reformatAvailability(
  availabilitySet: ProjectPlaceAvailability[],
  project?: Project,
): Record<string, { min: number; max: number }> {
  const availability = availabilitySet.reduce(
    (acc, cur) => {
      acc[cur.period] = { min: cur.min, max: cur.max };
      return acc;
    },
    {} as Record<string, { min: number; max: number }>,
  );

  project?.periods.forEach((period) => {
    if (!availability[period.id]) {
      availability[period.id] = { min: 0, max: 0 };
    }
  });

  return availability;
}
</script>
