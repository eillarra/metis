<template>
  <data-table
    :loading="isLoading"
    :columns="columns"
    :rows="rows"
    :query-columns="queryColumns"
    :hidden-columns="hiddenColumns"
    :form-component="EmailPlanDialog"
    :create-form-component="EmailPlanDialog"
    sort-by="send_at"
    :sort-desc="true"
    open-dialog
  />
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { storeToRefs } from 'pinia';

import { useStore } from '../../store';
import { formatDate } from '@/utils/dates';
import { useEmailPlanOptions } from './useEmailPlanOptions';

import DataTable from '@/components/tables/DataTable.vue';
import EmailPlanDialog from './EmailPlanDialog.vue';

const { t } = useI18n();
const { getTargetTypeLabel } = useEmailPlanOptions();
const store = useStore();
const { emailPlans, isLoading } = storeToRefs(store);

const queryColumns = ['subject', 'content', 'created_by_name', 'status'];
const hiddenColumns = ['content', 'created_at'];

const columns = [
  {
    name: 'status',
    field: 'status',
    label: t('field.status'),
    align: 'left',
    autoWidth: true,
    sortable: true,
    headerClasses: 'sticky-left',
    classes: 'sticky-left text-weight-medium',
  },
  {
    name: 'subject',
    field: 'subject',
    label: t('field.subject'),
    align: 'left',
    sortable: true,
    sort: (a: string, b: string) => a.localeCompare(b),
  },
  {
    name: 'target_type',
    field: 'target_type',
    label: t('form.email_plan.target_type'),
    align: 'left',
    autoWidth: true,
  },
  {
    name: 'send_at',
    field: 'send_at',
    label: t('field.send_at'),
    align: 'left',
    autoWidth: true,
    sortable: true,
    format: (val: string) => formatDate(val),
  },
  {
    name: 'recipient_count',
    field: 'recipient_count',
    label: t('recipient', 9),
    align: 'right',
    autoWidth: true,
    sortable: true,
  },
  {
    name: 'content',
    field: 'content',
    label: t('field.content'),
    align: 'left',
  },
];

const rows = computed(() => {
  return emailPlans.value.map((obj: EmailPlan) => {
    let status: string;

    if (obj.processed_at) {
      status = t('form.email_plan.status.sent');
    } else if (obj.is_draft) {
      status = t('form.email_plan.status.draft');
    } else if (obj.is_direct) {
      status = t('form.email_plan.status.direct');
    } else {
      status = t('form.email_plan.status.scheduled');
    }

    return {
      _self: obj,
      status,
      subject: obj.subject,
      target_type: obj.recipient_filters?.target_type ? getTargetTypeLabel(obj.recipient_filters.target_type) : '',
      send_at: obj.send_at,
      recipient_count: obj.recipient_count || 0,
      content: obj.content,
    };
  });
});
</script>
