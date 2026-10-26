<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h4 class="col-12 col-md-3 q-mt-none q-mb-none">{{ $t('contact', 9) }}</h4>
  </div>
  <data-table
    :columns="columns"
    :rows="rows"
    :query-columns="queryColumns"
    :form-component="ContactForm"
    :form-props="formProps"
    :create-form-component="ContactCreateForm"
    :create-form-props="formProps"
    :create-parent="obj.place"
    sort-by="name"
    hide-column-selector
    removable
    @remove:row="removeContact"
    in-dialog
  />
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios.ts';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { formatDate } from '@/utils/dates';

import { useStore } from '../../store.js';

import DataTable from '@/components/tables/DataTable.vue';
import ContactCreateForm from '../contacts/ContactCreateForm.vue';
import ContactForm from '../contacts/ContactForm.vue';

const props = defineProps<{
  obj: ProjectPlace;
  adminOnly?: boolean;
}>();

const { t } = useI18n();
const store = useStore();
const { places, educationPlaces } = storeToRefs(store);

const processing = ref(false);
const queryColumns = ['name', 'email', 'place'];
// Umbrella places only carry admins, so their contacts table has no mentor column and
// the contact forms do not offer the mentor flag.
const adminOnly = computed<boolean>(() => !!props.adminOnly || props.obj.place.is_umbrella);
const formProps = computed<Record<string, unknown>>(() => ({ adminOnly: adminOnly.value }));
// compute to get an updated list of contacts when contacts are added or removed;
// umbrella places come from the education places instead of the project's places
const place = computed<Place | undefined>(
  () =>
    places.value.find((p) => p.id === props.obj.place.id) ||
    educationPlaces.value.find((p) => p.id === props.obj.place.id),
);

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

const columns = computed(() =>
  adminOnly.value ? allColumns.filter((column) => column.name !== 'is_mentor') : allColumns,
);

const rows = computed(() => {
  return (place.value?.contacts || []).map((obj) => ({
    _self: obj,
    name: obj.user.name,
    is_mentor: obj.is_mentor,
    is_admin: obj.is_admin,
    email: obj.user.email,
    last_login: obj.user.last_login ? formatDate(obj.user.last_login) : '-',
  }));
});

function removeContact(row: { _self: Contact }) {
  if (processing.value) return;

  confirm(t('form.contact.confirm_delete', { name: row._self.user.name }), () => {
    processing.value = true;

    api
      .delete(row._self.self)
      .then(() => {
        store.deleteObj('contact', row._self);
        notify.success(t('form.contact.deleted'));
      })
      .finally(() => {
        processing.value = false;
      });
  });
}
</script>
