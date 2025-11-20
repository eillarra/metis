<template>
  <data-table
    :columns="columns"
    :rows="rows"
    :query-columns="queryColumns"
    :form-component="InternshipDialog"
    :create-form-component="InternshipCreateForm"
    :loading="isLoading"
    sort-by="start_date"
    open-dialog
  />
</template>

<script setup lang="ts">
import { computed, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { storeToRefs } from 'pinia';

import { getEvaluationSteps } from '@/utils/evaluations';

import DataTable from '@/components/tables/DataTable.vue';
import InternshipCreateForm from './InternshipCreateForm.vue';
import InternshipDialog from './InternshipDialog.vue';
import { useStore } from '../../store.js';

const { t } = useI18n();
const { isLoading } = storeToRefs(useStore());

const props = defineProps<{
  internships: Internship[];
  hasCertificate?: boolean;
}>();

const internships = computed(() => props.internships);

const queryColumns = ['student_name', 'student_number', 'place_name'];
const allColumns = [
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
    name: 'certificate',
    field: 'certificate',
    label: t('certificate'),
    align: 'center',
    autoWidth: true,
  },
  {
    name: 'student_name',
    field: 'student_name',
    required: true,
    label: t('student'),
    align: 'left',
    sortable: true,
    sort: (a: string, b: string) => a.localeCompare(b),
    headerClasses: 'sticky-left',
    classes: 'sticky-left',
  },
  {
    name: 'place_name',
    field: 'place_name',
    required: true,
    label: t('place'),
    align: 'left',
    sortable: true,
    sort: (a: string, b: string) => a.localeCompare(b),
  },
  {
    name: 'track_name',
    field: 'track_name',
    label: t('track'),
    align: 'left',
    sortable: true,
    autoWidth: true,
  },
  {
    name: 'block_name',
    field: 'block_name',
    label: t('program_block'),
    align: 'left',
    sortable: true,
    autoWidth: true,
  },
  {
    name: 'period_name',
    field: 'period_name',
    label: t('period'),
    align: 'left',
    sortable: true,
    autoWidth: true,
  },
  {
    name: 'check_hours',
    field: 'check_hours',
    label: t('hour', 9),
    align: 'right',
    autoWidth: true,
    classes: 'panno-mono-number',
    sortable: true,
    sort: (a: [number, boolean], b: [number, boolean]) => a[0] - b[0],
  },
  {
    name: 'steps_evaluation',
    field: 'evaluation_steps',
    label: t('evaluation', 9),
    align: 'left',
    autoWidth: true,
  },
  {
    name: 'steps_self_evaluation',
    field: 'self_evaluation_steps',
    label: t('self_evaluation', 9),
    align: 'left',
    autoWidth: true,
  },
  {
    name: 'disciplines',
    field: 'disciplines',
    label: t('discipline'),
    align: 'left',
  },
  {
    name: 'status',
    field: 'status',
    label: t('field.status'),
    align: 'left',
    sortable: true,
    autoWidth: true,
  },
  {
    name: 'start_date',
    field: 'start_date',
    label: t('field.start_date'),
    align: 'left',
    sortable: true,
    autoWidth: true,
  },
  {
    name: 'end_date',
    field: 'end_date',
    label: t('field.end_date'),
    align: 'left',
    sortable: true,
    autoWidth: true,
  },
  {
    name: 'has_breaks',
    field: 'has_breaks',
    label: t('break', 9),
    align: 'center',
  },
  {
    name: 'has_mentors',
    field: 'has_mentors',
    label: t('mentor', 9),
    align: 'center',
  },
  {
    name: 'is_approved',
    field: 'is_approved',
    label: t('field.approved'),
    align: 'center',
  },
];

const columns = computed(() => {
  let finalColumns = [...allColumns];

  if (!props.hasCertificate) {
    finalColumns.splice(
      finalColumns.findIndex((column) => column.name === 'certificate'),
      1,
    );
  }

  return finalColumns;
});

const statusLabels = {
  preplanning: t('internship_status.preplanning'),
  concept: t('internship_status.concept'),
  definitive: t('internship_status.definitive'),
  cancelled: t('internship_status.cancelled'),
  unsuccessful: t('internship_status.unsuccessful'),
};

const rows = computed(() => {
  return props.internships.map((obj: Internship) => {
    const hours = Number(String(obj._tags_dict?.['hours.total'] || '0:0').split(':')[0]) || 0;

    return {
      _self: obj,
      _class:
        obj.status === 'cancelled'
          ? 'bg-red-1'
          : obj.status === 'unsuccessful'
            ? 'bg-orange-1'
            : !obj.is_approved
              ? 'bg-yellow-1'
              : '',
      _remarks_endpoint: obj.rel_remarks,
      certificate: obj._tags_dict?.['certificate'],
      remarks: Number(obj._tags_dict?.['remarks.count']) || 0,
      student_name: (obj.Student?.User as StudentUser)?.name || '-',
      student_number: obj.Student?.number || '-',
      place_name: obj.Place?.name || '-',
      block_name: obj.Period?.ProgramInternship?.Block?.name || '-',
      period_name: obj.Period?.name || '-',
      track_name: obj.Track?.name || '-',
      check_hours: [
        hours,
        hours && (obj._tags_dict?.['hours.total'] || '-') == (obj._tags_dict?.['hours.approved'] || '-'),
      ],
      evaluation_steps: obj.status === 'definitive' && obj.is_approved ? getEvaluationSteps(obj) : [],
      self_evaluation_steps: obj.status === 'definitive' && obj.is_approved ? getEvaluationSteps(obj, true) : [],
      disciplines: obj.Discipline ? [obj.Discipline] : [],
      status: statusLabels[obj.status as keyof typeof statusLabels] || obj.status,
      start_date: obj.start_date,
      end_date: obj.end_date,
      has_mentors: obj.mentors.filter((mentor: Mentor) => mentor.user.last_login).length > 0,
      has_breaks: obj.breaks.length > 0,
      is_approved: obj.is_approved,
    };
  });
});

watch(internships, (val, oldVal) => {
  if (val.length !== oldVal.length && val.length > 0) {
    let finalColumns = [...allColumns];

    if (!val[0].tags.join(',').includes('intermediate.0:')) {
      finalColumns.splice(
        finalColumns.findIndex((column) => column.name === 'steps_evaluation'),
        1,
      );
    }

    if (!val[0].tags.join(',').includes('intermediate.0.self:')) {
      finalColumns.splice(
        finalColumns.findIndex((column) => column.name === 'steps_self_evaluation'),
        1,
      );
    }

    columns.value = finalColumns;
  }
});
</script>
