<template>
  <dialog-form :icon="iconGroupAdd" :title="$t('form.student.bulk.title')" small>
    <template #page>
      <div class="q-pa-lg">
        <q-file
          v-model="file"
          :label="$t('file')"
          accept=".xlsx"
          dense
          clearable
          class="q-mb-md"
          @update:model-value="resetPreview"
        >
          <template #prepend>
            <q-icon :name="iconAttachment" />
          </template>
          <template #append>
            <q-badge label=".xlsx" color="grey" />
          </template>
        </q-file>

        <p class="text-body2 text-grey-8 q-mb-md">{{ $t('form.student.bulk.schema_help') }}</p>

        <q-table flat dense hide-pagination :rows="schemaRows" :columns="schemaColumns" row-key="key" class="q-mb-md">
          <template #body-cell-required="props">
            <q-td :props="props" auto-width>
              <q-badge v-if="props.value" outline color="ugent" :label="$t('form.required')" />
              <q-badge v-else outline color="grey-6" :label="$t('form.optional')" />
            </q-td>
          </template>
        </q-table>

        <div class="q-mb-md">
          <div class="text-caption text-grey-8 q-mb-xs">{{ $t('form.student.bulk.valid_blocks') }}</div>
          <div class="q-gutter-x-xs">
            <q-badge v-for="block in blockNames" :key="`b-${block}`" outline color="dark" :label="block" />
          </div>
        </div>

        <div class="q-mb-md">
          <div class="text-caption text-grey-8 q-mb-xs">{{ $t('form.student.bulk.valid_tracks') }}</div>
          <div class="q-gutter-x-xs">
            <q-badge v-for="track in trackNames" :key="`t-${track}`" outline color="dark" :label="track" />
          </div>
        </div>

        <div v-if="preview" class="q-mt-md">
          <q-banner dense class="bg-grey-2">
            <div class="row q-gutter-md">
              <div>
                <span class="text-caption text-grey-8">{{ $t('form.student.bulk.valid_count') }}:</span>
                <span class="text-weight-medium q-ml-xs">{{ preview.valid_count }}</span>
              </div>
              <div>
                <span class="text-caption text-grey-8">{{ $t('form.student.bulk.error_count') }}:</span>
                <span class="text-weight-medium q-ml-xs" :class="preview.error_count > 0 ? 'text-negative' : ''">
                  {{ preview.error_count }}
                </span>
              </div>
            </div>
          </q-banner>

          <div v-if="preview.errors.length > 0" class="q-mt-sm">
            <div class="text-caption text-negative q-mb-xs">{{ $t('form.student.bulk.errors_list') }}</div>
            <q-scroll-area style="height: 160px" class="bg-red-1 rounded-borders">
              <q-list dense>
                <q-item v-for="(err, i) in preview.errors" :key="i" class="q-px-md">
                  <q-item-section>
                    <q-item-label class="text-body2">
                      <span class="text-weight-medium">{{ err.row }}</span>
                      <span class="q-mx-xs">—</span>
                      <span>{{ err.message }}</span>
                    </q-item-label>
                  </q-item-section>
                </q-item>
              </q-list>
            </q-scroll-area>
          </div>
        </div>
      </div>
    </template>
    <template #footer>
      <dialog-footer>
        <template #left>
          <q-btn
            outline
            color="ugent"
            :label="$t('form.student.bulk.download_template')"
            :disable="!project || downloading"
            :loading="downloading"
            @click="downloadTemplate"
          />
        </template>
        <q-btn
          unelevated
          color="blue-1"
          text-color="ugent"
          :label="$t('form.student.bulk.validate')"
          :disable="!file || submitting"
          :loading="submitting"
          @click="validate"
        />
        <q-btn
          v-if="canCreate"
          unelevated
          color="ugent"
          :label="$t('form.student.bulk.create')"
          :disable="submitting"
          :loading="submitting"
          @click="create"
        />
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';
import { confirm } from '@/dialog';

import { useStore } from '../../store.js';

import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';

import { iconAttachment, iconDownloadExcel, iconGroupAdd } from '@/icons';

interface BulkImportError {
  row: number;
  message: string;
}

interface BulkImportPreview {
  dry_run: boolean;
  total_rows: number;
  valid_count: number;
  error_count: number;
  errors: BulkImportError[];
  would_create: number;
  would_skip: number;
}

const emit = defineEmits(['create:obj']);

const props = defineProps<{
  parent?: object;
}>();

const { t } = useI18n();
const store = useStore();
const { project, programs } = storeToRefs(store);

const file = ref<File | null>(null);
const preview = ref<BulkImportPreview | null>(null);
const submitting = ref(false);
const downloading = ref(false);

const blockNames = computed<string[]>(() => {
  const names = new Set<string>();
  programs.value.forEach((program) => {
    program.blocks.forEach((block) => names.add(block.name));
  });
  return [...names].sort((a, b) => a.localeCompare(b));
});

const trackNames = computed<string[]>(() => {
  const names = new Set<string>();
  programs.value.forEach((program) => {
    program.tracks.forEach((track) => names.add(track.name));
  });
  return [...names].sort((a, b) => a.localeCompare(b));
});

const trackCount = computed<number>(() => {
  const ids = new Set<number>();
  programs.value.forEach((program) => {
    program.tracks.forEach((track) => ids.add(track.id));
  });
  return ids.size;
});

const singleTrackName = computed<string>(() => {
  let found: string | null = null;
  programs.value.forEach((program) => {
    program.tracks.forEach((track) => {
      if (found === null) found = track.name;
    });
  });
  return found ?? '';
});

const trackRequired = computed<boolean>(() => trackCount.value > 1);

const schemaRows = computed(() => [
  { key: 'name', required: true, label: t('field.name'), description: t('form.student.bulk.col.name_desc') },
  { key: 'email', required: true, label: t('field.email'), description: t('form.student.bulk.col.email_desc') },
  {
    key: 'student_number',
    required: true,
    label: t('field.student_number', 1),
    description: t('form.student.bulk.col.student_number_desc'),
  },
  {
    key: 'block_name',
    required: true,
    label: t('program_block', 1),
    description: t('form.student.bulk.col.block_name_desc'),
  },
  {
    key: 'track_name',
    required: trackRequired.value,
    label: t('track', 1),
    description:
      trackCount.value === 1
        ? t('form.student.bulk.col.track_name_desc_single', { name: singleTrackName.value })
        : t('form.student.bulk.col.track_name_desc'),
  },
]);

const schemaColumns = computed(() => [
  { name: 'label', field: 'label', label: t('form.student.bulk.bulk_import'), align: 'left' as const, sortable: true },
  { name: 'required', field: 'required', label: t('form.required'), align: 'left' as const },
  { name: 'description', field: 'description', label: t('field.description'), align: 'left' as const },
]);

const canCreate = computed(
  () => preview.value !== null && preview.value.valid_count > 0 && preview.value.error_count === 0,
);

function resetPreview() {
  preview.value = null;
}

function buildFormData(dryRun: boolean): FormData {
  const formData = new FormData();
  if (file.value) {
    formData.append('file', file.value);
  }
  formData.append('dry_run', dryRun ? 'true' : 'false');
  return formData;
}

async function validate() {
  if (!file.value || !project.value) return;
  submitting.value = true;
  preview.value = null;
  try {
    const res = await api.post<BulkImportPreview>(`${project.value.self}bulk-import/`, buildFormData(true), {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    preview.value = res.data;
  } catch (error) {
    notify.apiError(error as any);
  } finally {
    submitting.value = false;
  }
}

function create() {
  const currentProject = project.value;
  if (!file.value || !currentProject || !preview.value) return;
  const count = preview.value.valid_count;
  confirm(t('form.student.bulk.confirm', count), async () => {
    submitting.value = true;
    try {
      await api.post(`${currentProject.self}bulk-import/`, buildFormData(false), {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      notify.success(t('form.student.bulk.success', count));
      store.fetchStudents();
      emit('create:obj');
    } catch (error) {
      notify.apiError(error as any);
    } finally {
      submitting.value = false;
    }
  });
}

async function downloadTemplate() {
  if (!project.value) return;
  downloading.value = true;
  try {
    const res = await api.get(`${project.value.self}bulk-import-template/`, { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'students_bulk_import_template.xlsx');
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
  } catch (error) {
    notify.apiError(error as any);
  } finally {
    downloading.value = false;
  }
}
</script>
