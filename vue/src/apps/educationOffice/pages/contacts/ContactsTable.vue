<template>
  <data-table
    :columns="columns"
    :rows="rows"
    :query-columns="queryColumns"
    :form-component="ContactForm"
    :create-form-component="ContactCreateForm"
    :loading="isLoading"
    sort-by="name"
  />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { formatDate } from '@/utils/dates';

import { useStore } from '../../store.js';

import DataTable from '@/components/tables/DataTable.vue';
import ContactCreateForm from './ContactCreateForm.vue';
import ContactForm from './ContactForm.vue';

const { t } = useI18n();
const store = useStore();
const { isLoading } = storeToRefs(store);

const props = defineProps<{
  contacts: Contact[];
}>();

const queryColumns = ['name', 'email', 'place'];

const allColumns = [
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
    name: 'place',
    field: 'place',
    label: t('place'),
    align: 'left',
    sortable: true,
  },
  {
    name: 'is_mentor',
    field: 'is_mentor',
    label: t('mentor'),
    align: 'center',
  },
  {
    name: 'is_admin',
    field: 'is_admin',
    label: t('admin'),
    align: 'center',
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

const columns = allColumns;

const rows = computed(() => {
  return props.contacts.map((obj) => ({
    _self: obj,
    name: obj.user.name,
    is_mentor: obj.is_mentor,
    is_admin: obj.is_admin,
    place: obj.Place?.name || '-',
    email: obj.user.email,
    last_login: obj.user.last_login ? formatDate(obj.user.last_login) : '-',
  }));
});
</script>
