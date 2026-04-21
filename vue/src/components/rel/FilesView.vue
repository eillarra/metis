<template>
  <div>
    <div class="row q-col-gutter-sm">
      <slot name="title">
        <h4 class="col-12 col-md q-mt-none q-mb-lg">{{ $t('document', 9) }}</h4>
      </slot>
      <q-space />
      <div v-if="!readOnly" class="col-6 col-md text-right ugent__create-btn">
        <q-btn
          unelevated
          color="blue-1"
          :label="$t('form.new')"
          :icon="iconAdd"
          class="text-ugent"
          @click="dialogVisible = true"
        />
      </div>
    </div>
    <div v-if="loading" class="flex flex-center q-mt-xl">
      <q-spinner color="grey-3" size="4em" />
    </div>
    <no-results v-else-if="!filteredFiles.length && !autoFiles?.length" />
    <div v-else class="row q-col-gutter-sm">
      <div v-for="file in filteredFiles" :key="file.id" :class="cardCols">
        <file-card
          :title="file.description"
          :file-type="getFileExtension(file.url)"
          :file="file"
          :btn-size="btnSize"
          :read-only="readOnly"
          :create-only="createOnly"
          @delete="deleteRelatedFile"
        >
          <template #badges>
            <visibility-badges :tags="file.tags" />
          </template>
        </file-card>
      </div>
      <auto-file-cards v-if="autoFiles" :autoFiles="autoFiles" :btnSize="btnSize" />
    </div>
    <q-dialog v-model="dialogVisible">
      <dialog-form small :icon="iconAdd" :title="$t('file')">
        <template #page>
          <div class="q-pa-lg">
            {{ customCreateDescription }}
            <div class="row q-col-gutter-sm">
              <q-file v-model="file" :label="$t('file')" :accept="selectedAccept" dense clearable class="col-12">
                <template #prepend>
                  <q-icon :name="iconAttachment" />
                </template>
                <template #append>
                  <q-badge :label="selectedAccept" color="grey" />
                </template>
              </q-file>
              <q-select
                v-if="typeOptions"
                v-model="fileType"
                :label="$t('field.type')"
                :options="typeOptions"
                emit-value
                map-options
                class="col-12"
                dense
                options-dense
                :disable="typeOptions.length === 1"
              />
              <q-input
                v-if="fileType === null"
                v-model="formData.description"
                :label="$t('field.description')"
                dense
                class="col-12"
              />
              <div v-if="showDateSelects" class="col-12">
                <div class="row q-col-gutter-x-lg">
                  <date-select
                    v-model="fileStartDate"
                    type="date"
                    :label="$t('field.start_date')"
                    clearable
                    class="col-12 col-md"
                  />
                  <date-select
                    v-model="fileEndDate"
                    type="date"
                    :label="$t('field.end_date')"
                    clearable
                    class="col-12 col-md"
                  />
                </div>
              </div>
              <visibility-options
                v-if="visibilityOptions && fileType === null"
                v-model="formData.tags"
                :options="visibilityOptions"
                class="col-12"
              />
            </div>
          </div>
        </template>
        <template #footer>
          <dialog-footer>
            <q-btn
              unelevated
              @click="addRelatedFile"
              color="ugent"
              :label="$t('form.file.create.new')"
              :disable="!file || !formData.description || (showDateSelects && (!fileStartDate || !fileEndDate))"
            />
          </dialog-footer>
        </template>
      </dialog-form>
    </q-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { formatDate } from '@/utils/dates';

import FileCard from '@/components/FileCard.vue';
import NoResults from '@/components/NoResults.vue';
import DateSelect from '@/components/forms/DateSelect.vue';
import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import VisibilityBadges from '@/components/forms/VisibilityBadges.vue';
import VisibilityOptions from '@/components/forms/VisibilityOptions.vue';
import AutoFileCards from './AutoFileCards.vue';

import { iconAdd, iconAttachment } from '@/icons';

const { t } = useI18n();

const props = defineProps<{
  apiEndpoint: ApiEndpoint;
  autoFiles?: AutoFile[];
  accept?: string;
  cardCols?: string;
  customCreateDescription?: string;
  typeOptions?: FileTypeOption[];
  filterTypes?: string[];
  visibilityOptions?: string[];
  readOnly?: boolean;
  createOnly?: boolean;
}>();

const btnSize = '13px';

const cardCols = computed<string>(() => props.cardCols ?? 'col-12 col-sm-4 col-md-2');

const loading = ref<boolean>(true);
const dialogVisible = ref<boolean>(false);
const files = ref<RelatedFile[]>([]);
const file = ref<File | null>(null);
const fileType = ref<string | null>(props.typeOptions?.[0]?.value ?? null);
const fileStartDate = ref<string | null>(null);
const fileEndDate = ref<string | null>(null);
const formData = ref({
  description: props.typeOptions?.[0]?.label ?? null,
  tags: props.typeOptions?.[0]?.value !== undefined ? getDefaultTags(props.typeOptions[0].value) : [],
});

const filteredFiles = computed<RelatedFile[]>(() => {
  if (!props.filterTypes) return files.value;
  return files.value.filter((file) => props.filterTypes?.some((type) => file.tags.includes(`_type:${type}`)));
});

const selectedTypeOption = computed<FileTypeOption | undefined>(() => {
  return props.typeOptions?.find((type) => type.value === fileType.value);
});

const showDateSelects = computed<boolean>(() => {
  return selectedTypeOption.value?.date_select || false;
});

const selectedAccept = computed<string>(() => {
  return selectedTypeOption.value?.accept || props.accept || '.pdf';
});

function getFileExtension(url: string): string {
  const fileName = url.split('/').pop() || '';
  return fileName.split('.').pop()?.toLowerCase() || '';
}

async function fetchRelatedFiles() {
  if (!props.apiEndpoint) return;
  await api.get<RelatedFile[]>(props.apiEndpoint).then((res) => {
    files.value = res.data.sort((a, b) => a.description.localeCompare(b.description));
    loading.value = false;
  });
}

async function addRelatedFile() {
  if (!props.apiEndpoint || !formData.value.description || !file.value) return;

  // Only regenerate tags for predefined file types (not "Other")
  if (selectedTypeOption.value && fileType.value) {
    formData.value.tags = getDefaultTags(fileType.value);

    if (showDateSelects.value && fileStartDate.value && fileEndDate.value) {
      const df = 'MM-DD';
      formData.value.tags.push(`start_date:${fileStartDate.value}`);
      formData.value.tags.push(`end_date:${fileEndDate.value}`);
      formData.value.description += ` (${formatDate(fileStartDate.value, df)}/${formatDate(fileEndDate.value, df)})`;
    }
  }
  // For "Other" files (fileType === null), formData.value.tags already contains
  // the visibility tags set by the VisibilityOptions component

  const multipartFormData = new FormData();
  multipartFormData.append('file', file.value);
  multipartFormData.append('json', JSON.stringify(formData.value));

  api
    .post<RelatedFile>(props.apiEndpoint, multipartFormData, {
      headers: {
        'Content-Disposition': 'attachment; filename=' + file.value.name,
        'Content-Type': 'multipart/form-data',
      },
    })
    .then((res) => {
      notify.success(t('form.file.create.success'));
      files.value.push(res.data);
      reset();
    });
}

function deleteRelatedFile(file: RelatedFile) {
  confirm(t('form.file.confirm_delete'), () => {
    api.delete(file.self).then(() => {
      notify.success(t('form.file.deleted'));
      files.value.splice(files.value.indexOf(file), 1);
    });
  });
}

fetchRelatedFiles();

watch(() => props.apiEndpoint, fetchRelatedFiles);

watch(fileType, (val) => {
  if (val) {
    const option = props.typeOptions?.find((type) => type.value === val);
    formData.value.description = option?.label || '';
    formData.value.tags = getDefaultTags(val);
  } else {
    formData.value.description = null;
    formData.value.tags = [];
  }
});

function reset() {
  file.value = null;
  formData.value.description = null;
  formData.value.tags = [];
  dialogVisible.value = false;
}

function getDefaultTags(fileType: string | null): Tags {
  if (!fileType) return [];

  const selected = props.typeOptions?.find((type) => type.value === fileType);
  const tags = selected?.visibility?.map((vis) => `_visible:${vis}`) || [];

  tags.push(`_type:${fileType}`);

  if (fileType.includes('portfolio.')) tags.push('_type:portfolio');

  if (selected?.extra_tags) tags.push(...selected.extra_tags);

  return tags;
}
</script>
