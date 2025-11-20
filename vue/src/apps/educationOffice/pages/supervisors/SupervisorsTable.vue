<template>
  <data-table
    :columns="columns"
    :rows="rows"
    :query-columns="queryColumns"
    :form-component="SupervisorForm"
    :create-form-component="SupervisorCreateForm"
    :loading="isLoading"
    sort-by="name"
  />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { storeToRefs } from 'pinia';

import { formatDate } from '@/utils/dates';

import DataTable from '@/components/tables/DataTable.vue';
import SupervisorCreateForm from './SupervisorCreateForm.vue';
import SupervisorForm from './SupervisorForm.vue';
import { useStore } from '../../store.js';

const { t } = useI18n();
const { isLoading } = storeToRefs(useStore());

const props = defineProps<{
  supervisors: ProjectSupervisor[];
}>();

const queryColumns = ['name', 'email'];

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
    sortable: true,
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
  return props.supervisors.map((obj) => ({
    _self: obj,
    name: obj.user.name,
    email: obj.user.email,
    last_login: obj.user.last_login ? formatDate(obj.user.last_login) : '-',
  }));
});
</script>
