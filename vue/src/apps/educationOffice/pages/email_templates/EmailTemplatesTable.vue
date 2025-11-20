<template>
  <data-table
    :columns="columns"
    :rows="rows"
    :query-columns="queryColumns"
    :hidden-columns="hiddenColumns"
    :form-component="EmailTemplateDialog"
    :loading="loading"
    sort-by="name"
    open-dialog
  />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

import DataTable from '@/components/tables/DataTable.vue';
import EmailTemplateDialog from './EmailTemplateDialog.vue';

const { t } = useI18n();

const props = defineProps<{
  emailTemplates: EmailTemplate[];
  loading?: boolean;
}>();

const queryColumns = ['code', 'subject', 'description'];
const hiddenColumns = ['subject'];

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
    name: 'code',
    field: 'code',
    label: t('field.code'),
    align: 'left',
    autoWidth: true,
    sortable: true,
    sort: (a: string, b: string) => a.localeCompare(b),
    headerClasses: 'sticky-left',
    classes: 'sticky-left',
  },
  {
    name: 'subject',
    field: 'subject',
    label: t('field.subject'),
    align: 'left',
  },
  {
    name: 'description',
    field: 'description',
    label: t('field.description'),
    align: 'left',
  },
  {
    name: 'language',
    field: 'language',
    label: t('language'),
    align: 'left',
  },
];

const rows = computed(() => {
  return props.emailTemplates.map((obj: EmailTemplate) => ({
    _self: obj,
    _remarks_endpoint: obj.rel_remarks,
    _remarks_title: obj.code,
    _remarks_visibility_options: [],
    remarks: Number(obj._tags_dict?.['remarks.count']) || 0,
    code: obj.code,
    subject: obj.subject,
    description: obj.description,
    language: obj.language.toUpperCase(),
  }));
});
</script>
