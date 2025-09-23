<template>
  <q-card square bordered flat class="column full-height">
    <q-card-section class="full-width">
      <div class="text-body1 ellipsis-3-lines">{{ title }}</div>
    </q-card-section>

    <q-space />

    <q-card-section class="q-pt-none">
      <div class="q-gutter-x-xs q-mb-sm">
        <q-badge v-if="isRelatedFile && hasPublicAccess" outline color="grey-8" class="text-caption"
          >&nbsp;<q-icon :name="iconShared" />&nbsp;
        </q-badge>
        <slot name="badges" />
        <q-badge v-if="fileType === 'pdf'" outline dense color="red" label="PDF" class="text-caption" />
        <q-badge v-else-if="fileType === 'docx'" outline dense color="blue" label="Word" class="text-caption" />
        <q-badge
          v-else-if="fileType && ['xlsx', 'xls'].includes(fileType)"
          outline
          dense
          color="green"
          label="Excel"
          class="text-caption"
        />
      </div>
      <div v-if="!isRelatedFile">
        <q-skeleton type="text" animation="none" />
        <q-skeleton type="text" animation="none" width="60%" />
      </div>
    </q-card-section>
    <q-separator />
    <q-card-actions class="use-default-q-btn">
      <template v-if="isRelatedFile">
        <q-btn
          flat
          round
          :href="file!.url"
          target="_blank"
          :icon="iconDownload"
          :size="btnSize"
          :title="$t('action.download')"
        />
        <q-btn
          v-if="hasPublicAccess"
          flat
          round
          :icon="iconCopy"
          :size="btnSize"
          @click="copySharedUrl"
          :title="$t('shared_files.copy_url')"
        />
        <q-space />
        <q-btn
          v-if="!readOnly && !createOnly"
          flat
          round
          :icon="iconDelete"
          :size="btnSize"
          color="red"
          @click="confirmDelete"
          :title="$t('action.delete')"
        />
      </template>
      <slot name="actions" />
    </q-card-actions>
  </q-card>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import { copyToClipboard } from 'quasar';

import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { api } from '@/axios';

import { iconCopy, iconDelete, iconDownload, iconShared } from '@/icons';

const { t } = useI18n();

const props = defineProps<{
  title: string;
  fileType?: string | undefined;
  file?: RelatedFile;
  btnSize?: string;
  readOnly?: boolean;
  createOnly?: boolean;
}>();

const emit = defineEmits<{
  delete: [file: RelatedFile];
}>();

const isRelatedFile = computed(() => !!props.file);

const hasPublicAccess = computed(() => {
  return isRelatedFile.value && !!props.file?.shared_url;
});

async function copySharedUrl() {
  const sharedUrl = props.file?.shared_url;

  if (!sharedUrl) {
    notify.error(t('shared_files.copy_failed'));
    return;
  }

  try {
    await copyToClipboard(sharedUrl);
    notify.info(t('copied_to_clipboard'));
  } catch (error) {
    console.error('Error copying shared URL:', error);
    notify.error(t('shared_files.copy_failed'));
  }
}

function confirmDelete() {
  if (!props.file) return;

  confirm(t('form.file.confirm_delete'), () => {
    api.delete(props.file!.self).then(() => {
      notify.success(t('form.file.deleted'));
      emit('delete', props.file!);
    });
  });
}
</script>

<style scoped>
.ellipsis-3-lines {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
