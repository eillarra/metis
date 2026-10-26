<template>
  <full-dialog :icon="iconUmbrella" :title="obj.place.name">
    <template #menu>
      <q-list :dense="$q.screen.gt.sm" class="q-mt-xs">
        <q-item-label header>{{ $t('umbrella_place') }}</q-item-label>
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
          clickable
          data-test="members-tab"
          @click="tab = 'members'"
          :active="tab == 'members'"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconPlace" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('place', 9) }}</q-item-section>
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
                <q-input v-model="obj.place.name" dense :label="$t('field.name')" />
                <q-input v-model="obj.place.code" dense :label="$t('field.code')" />
              </div>
            </div>
            <div class="col-12 col-md">
              <info-box>
                <div class="row no-wrap items-start q-gutter-x-sm">
                  <q-icon :name="iconInfo" color="ugent" size="14px" class="q-mt-xs" />
                  <p class="q-mb-none">{{ $t('form.place.create.umbrella_intro') }}</p>
                </div>
              </info-box>
            </div>
          </div>
        </q-tab-panel>
        <q-tab-panel name="contacts">
          <place-contacts :obj="obj" admin-only />
        </q-tab-panel>
        <q-tab-panel name="members">
          <div class="row q-col-gutter-sm q-mb-lg">
            <h4 class="col-12 col-md-6 q-mt-none q-mb-none">{{ $t('member_place', 9) }}</h4>
            <div class="col"></div>
            <q-select
              v-model="memberFilter"
              :options="memberFilterOptions"
              dense
              rounded
              outlined
              emit-value
              map-options
              options-dense
              :label="$t('member_places_filter')"
              class="col-6 col-md-3"
              data-test="member-filter"
            />
          </div>
          <data-table
            :columns="memberColumns"
            :rows="memberRows"
            :query-columns="['name']"
            :create-form-component="MemberPlaceCreateForm"
            :create-parent="umbrella"
            :loading="processing"
            sort-by="name"
            hide-column-selector
            removable
            in-dialog
            @remove:row="removeMember"
          >
            <template #actions="{ row }">
              <q-icon
                v-if="editTarget(row._self)"
                :name="iconEdit"
                :size="iconSize"
                color="ugent"
                class="cursor-pointer"
                data-test="edit-member"
                @click.stop="editMember(row._self)"
              />
            </template>
          </data-table>
          <div v-if="!memberRows.length" class="text-grey-6">
            {{ (umbrella.children || []).length ? $t('no_member_places_in_project') : $t('no_member_places') }}
          </div>
        </q-tab-panel>
        <q-tab-panel name="remarks">
          <remarks-view :api-endpoint="obj.place.rel_remarks" :visibility-options="['student']" />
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
      <dialog-footer v-if="tab == 'info'">
        <form-btn
          @click="save"
          :loading="savingPlace"
          unelevated
          color="ugent"
          :label="$t('form.place.save')"
          :disable="!obj.place.name || !obj.place.code"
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
import { useStore } from '../../store.js';

import DataTable from '@/components/tables/DataTable.vue';
import FullDialog from '@/components/FullDialog.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import EmailsView from '@/components/emails/EmailsView.vue';
import InfoBox from '@/components/InfoBox.vue';
import RemarksView from '@/components/rel/RemarksView.vue';
import PlaceContacts from './PlaceContacts.vue';
import MemberPlaceCreateForm from './MemberPlaceCreateForm.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import {
  iconChat,
  iconChatBadge,
  iconContacts,
  iconEdit,
  iconEmails,
  iconInfo,
  iconPlace,
  iconUmbrella,
} from '@/icons';

const emit = defineEmits<{
  'edit:row': [row: { _self: ProjectPlace }];
}>();

const props = defineProps<{
  obj: ProjectPlace;
}>();

const { t } = useI18n();
const store = useStore();
const { education, emails, educationPlaces, projectPlaces } = storeToRefs(store);

const tab = ref('info');
const obj = ref<ProjectPlace>(props.obj);
const savingPlace = ref<boolean>(false);
const processing = ref<boolean>(false);
const memberFilter = ref<'project' | 'all'>('project');
const iconSize = '16px';

// The members tab follows the store, so the table refreshes right after an add or a remove.
const umbrella = computed<Place>(
  () => educationPlaces.value.find((place) => place.id === obj.value.place.id) || obj.value.place,
);

const memberFilterOptions = computed(() => [
  { label: t('in_project'), value: 'project' },
  { label: t('all'), value: 'all' },
]);

const memberColumns = computed(() => [
  {
    name: 'name',
    field: 'name',
    required: true,
    label: t('field.name'),
    align: 'left',
    sortable: true,
    headerClasses: 'sticky-left',
    classes: 'sticky-left',
  },
  {
    name: 'location',
    field: 'location',
    label: t('place_location'),
    align: 'left',
    sortable: true,
  },
  {
    name: 'type',
    field: 'type',
    label: t('place_type'),
    align: 'left',
  },
  {
    name: 'has_admins',
    field: 'has_admins',
    label: t('admin', 9),
    align: 'center',
  },
  {
    name: 'actions',
    field: 'actions',
    label: '',
    align: 'center',
  },
]);

const memberRows = computed(() => {
  const rows = (umbrella.value.children || []).map((child) => {
    const place = educationPlaces.value.find((candidate) => candidate.id === child.id);
    const location = education.value?.place_locations.find((candidate) => candidate.id === place?.location);
    const type = education.value?.place_types.find((candidate) => candidate.id === place?.type);
    // Fall back to the city of the place's address when it has no education place location.
    const address = place?.addresses?.find((candidate) => candidate.city);

    return {
      _self: place || (child as unknown as Place),
      // The education place is the source of truth: the umbrella's children payload keeps
      // the values from the last list load, so a renamed member must not show its old name.
      name: place?.name || child.name,
      location: place ? location?.name || address?.city || '-' : child.location_name || '-',
      type: type?.name || '-',
      has_admins: !!place?.contacts?.some((contact) => contact.is_admin),
    };
  });

  // Only the member places that are offered to the selected project can be edited from here.
  return memberFilter.value === 'all' ? rows : rows.filter((row) => editTarget(row._self));
});

const hasRemarks = computed<boolean>(() => (Number(obj.value.place._tags_dict?.['remarks.count']) || 0) > 0);

function removeMember(row: { _self: { id: number; name: string } }) {
  const place = row._self;
  if (processing.value) return;

  confirm(t('form.place.confirm_remove_member', { name: place.name }), async () => {
    processing.value = true;
    try {
      await store.setUmbrellaMembers(umbrella.value, { add: [], remove: [place.id] });
      notify.success(t('form.place.saved'));
    } catch (error) {
      notify.apiError(error as AxiosError);
    } finally {
      processing.value = false;
    }
  });
}

function editTarget(place: { id: number }): ProjectPlace | undefined {
  return projectPlaces.value.find((projectPlace) => projectPlace.place.id === place.id);
}

function editMember(place: { id: number }) {
  const target = editTarget(place);
  if (target) {
    emit('edit:row', { _self: target });
  }
}

function save() {
  if (savingPlace.value) return;

  savingPlace.value = true;
  api
    .put<Place>(obj.value.place.self, {
      ...obj.value.place,
    })
    .then(({ data }) => {
      store.updateObj('place', data);
      notify.success(t('form.place.saved'));
    })
    .catch((error) => notify.apiError(error as AxiosError))
    .finally(() => {
      savingPlace.value = false;
    });
}
</script>
