<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h4 class="col-12 col-md-3 q-mt-none q-mb-none">
      {{ $t('supervisor', 9) }}
    </h4>
  </div>
  <data-table
    :columns="columns"
    :rows="rows"
    sort-by="name"
    hide-toolbar
    hide-pagination
    :removable="editable"
    @remove:row="removeSupervisor"
  />
  <div v-if="editable">
    <h6 class="col-12 col-md-3 q-my-md">{{ $t('supervisor', 9) }}</h6>
    <div class="row q-col-gutter-lg" v-if="availableSupervisors.length">
      <div class="col-12 col-md-4" v-for="supervisor in availableSupervisors" :key="supervisor.id">
        <q-card square bordered flat>
          <q-card-section class="q-pt-xs">
            <div class="q-my-md">{{ supervisor.user.name }}</div>
            <div class="text-body2">
              <div v-if="supervisor.user.last_login">
                - {{ $t('field.last_login') }}: {{ formatDate(supervisor.user.last_login) }}
              </div>
            </div>
          </q-card-section>
          <q-separator />
          <q-card-actions>
            <q-btn dense :disable="processing" flat color="ugent" @click="addSupervisor(supervisor.user.id)">
              {{ $t('form.add') }}
            </q-btn>
          </q-card-actions>
        </q-card>
      </div>
    </div>
    <div v-else class="row q-col-gutter-lg q-mr-lg">
      <div class="col-12 col-md-4">
        <div class="bg-yellow-2 q-pa-md">{{ $t('form.supervisor.no_more_users') }}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios.ts';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { formatDate } from '@/utils/dates';

import { useStore } from '../store.js';

import DataTable from '@/components/tables/DataTable.vue';

const emit = defineEmits(['update:obj']);

const props = defineProps<{
  obj: Internship;
  editable?: boolean;
}>();

const { t } = useI18n();
const store = useStore();
const { project, supervisors } = storeToRefs(store);

const obj = ref<Internship>(props.obj);
const processing = ref<boolean>(false);

const availableSupervisors = computed<ProjectSupervisor[]>(() => {
  if (!project.value) return [];
  return supervisors.value.filter((c) => !obj.value.supervisors.find((m) => m.user.id === c.user.id));
});

const columns = [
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
    name: 'email',
    field: 'email',
    label: t('field.email'),
    align: 'left',
  },
  {
    name: 'last_login',
    field: 'last_login',
    label: t('field.last_login'),
    align: 'left',
    sortable: true,
  },
];

const rows = computed(() => {
  return props.obj.supervisors.map((obj: Supervisor) => ({
    _self: obj,
    name: obj.user.name,
    email: obj.user.email,
    last_login: obj.user.last_login ? formatDate(obj.user.last_login) : '-',
  }));
});

function addSupervisor(userId: number) {
  processing.value = true;
  api
    .post(`${obj.value.self}add_supervisor/`, { user_id: userId })
    .then((res) => {
      obj.value.supervisors.push(res.data);
      notify.success(t('form.supervisor.added'));
      emit('update:obj', obj.value);
    })
    .finally(() => {
      processing.value = false;
    });
}

function removeSupervisor(row: { _self: object }) {
  confirm(t('form.supervisor.confirm_delete', { name: (row._self as Supervisor).user.name }), () => {
    const userId = (row._self as Supervisor).user.id;
    processing.value = true;
    api
      .post(`${obj.value.self}remove_supervisor/`, { user_id: userId })
      .then(() => {
        obj.value.supervisors = obj.value.supervisors.filter((m) => m.user.id !== userId);
        notify.success(t('form.supervisor.deleted'));
        emit('update:obj', obj.value);
      })
      .finally(() => {
        processing.value = false;
      });
  });
}
</script>
