<template>
  <data-table
    :columns="columns"
    :rows="rows"
    :query-columns="queryColumns"
    :hidden-columns="hiddenColumns"
    :form-component="PlaceDialog"
    :create-form-component="ProjectPlaceCreateForm"
    :bulk-component="UmbrellaCreateDialog"
    :bulk-icon="iconUmbrella"
    :bulk-tooltip="$t('form.place.create.umbrella')"
    :loading="isLoading || loading"
    sort-by="name"
    open-dialog
  />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { storeToRefs } from 'pinia';

import DataTable from '@/components/tables/DataTable.vue';
import PlaceDialog from './PlaceDialog.vue';
import UmbrellaEditDialog from './UmbrellaEditDialog.vue';
import ProjectPlaceCreateForm from './ProjectPlaceCreateForm.vue';
import UmbrellaCreateDialog from './UmbrellaCreateDialog.vue';
import { usePlaceFileTypes } from '@/composables/usePlaceFileTypes.ts';
import { useStore } from '../../store.js';
import { iconUmbrella } from '@/icons';

const { t } = useI18n();
const { isLoading, project } = storeToRefs(useStore());
const { placeFileTypes } = usePlaceFileTypes(project);

const props = defineProps<{
  projectPlaces: ProjectPlace[];
  loading?: boolean;
}>();

const queryColumns = ['name', 'code'];
const hiddenColumns = ['code'];

const columns = [
  {
    name: 'remarks',
    field: 'remarks',
    required: true,
    label: null,
    align: 'left',
    autoWidth: true,
    headerClasses: 'sticky-left',
    classes: 'sticky-left',
  },
  {
    name: 'files',
    field: 'files',
    required: true,
    label: null,
    align: 'left',
    autoWidth: true,
    headerClasses: 'sticky-left',
    classes: 'sticky-left',
  },
  {
    name: 'name',
    field: 'name',
    required: true,
    label: t('field.name'),
    align: 'left',
    sortable: true,
    sort: (a: string, b: string) => a.localeCompare(b),
    headerClasses: 'sticky-left',
    classes: 'sticky-left',
  },
  {
    name: 'code',
    field: 'code',
    label: t('field.code'),
    align: 'left',
    sortable: true,
    sort: (a: string, b: string) => a.localeCompare(b),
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
    name: 'mentors',
    field: 'mentors',
    label: t('mentor', 9),
    align: 'left',
  },
  {
    name: 'disciplines',
    field: 'disciplines',
    label: t('discipline', 9),
    align: 'left',
  },
];

const rows = computed(() => {
  return props.projectPlaces.map((obj: ProjectPlace) => ({
    _self: obj,
    _class: obj.place.is_umbrella ? 'bg-grey-2' : obj.place.is_flagged ? 'bg-orange-1' : '',
    _files_endpoint: obj.place.rel_files,
    _files_title: obj.place.name,
    _files_type_options: placeFileTypes.value,
    _files_visibility_options: ['place', 'student'],
    files: (() => {
      const typeCodes = placeFileTypes.value.filter((t) => t.value !== null).map((t) => t.value as string);
      if (!typeCodes.length) return Number(obj.place._tags_dict?.['files.count']) || 0 ? 'partial' : 'none';
      const uploaded = typeCodes.filter((code) => obj.place._tags_dict?.[code] === 'uploaded');
      if (!uploaded.length) return 'none';
      return uploaded.length === typeCodes.length ? 'complete' : 'partial';
    })(),
    _remarks_endpoint: obj.place.rel_remarks,
    _remarks_title: obj.place.name,
    _remarks_visibility_options: ['student'],
    remarks: Number(obj.place._tags_dict?.['remarks.count']) || 0,
    name: obj.place.name,
    code: obj.place.code,
    // -----
    // Umbrella rows show the umbrella marker instead of the documents indicator and
    // open their own edit dialog.
    _files_icon: obj.place.is_umbrella ? iconUmbrella : undefined,
    _files_icon_tooltip: obj.place.is_umbrella ? t('umbrella_place') : undefined,
    _form_component: obj.place.is_umbrella ? UmbrellaEditDialog : undefined,
    type: obj.place.Type?.name || '-',
    disciplines: obj.Disciplines,
    has_admins: !!obj.place.contacts.filter((contact) => contact.is_admin).length,
    mentors:
      obj.place.contacts
        .filter((contact) => contact.is_mentor)
        .map((contact) => contact.user.name)
        .join(', ') || '-',
  }));
});
</script>
