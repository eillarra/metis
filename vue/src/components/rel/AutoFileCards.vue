<template>
  <div v-for="file in files" :key="file.url" class="col-12 col-sm-4 col-md-2">
    <file-card :title="file.description" :file-type="file.type" class="column full-height">
      <template #badges>
        <q-badge outline :ripple="false" dense color="grey-8" class="text-caption">
          <q-icon :name="iconRobot" class="q-mr-xs" />auto
        </q-badge>
        <visibility-badges v-if="!hideVisibilityBadges" :tags="file.tags" />
      </template>
      <template #actions>
        <q-btn flat round :href="file.url" target="_blank" :icon="iconDownload" :size="btnSize || '13px'" />
      </template>
    </file-card>
  </div>
</template>

<script lang="ts" setup>
import { computed } from 'vue';

import FileCard from '@/components/FileCard.vue';
import VisibilityBadges from '@/components/forms/VisibilityBadges.vue';

import { iconRobot, iconDownload } from '@/icons';

const props = defineProps<{
  autoFiles: AutoFile[];
  btnSize?: string;
  hideVisibilityBadges?: boolean;
}>();

const files = computed<AutoFile[]>(() =>
  props.autoFiles.map((autoFile) => ({
    ...autoFile,
    type: autoFile.url.split('.').pop() || undefined,
  })),
);
</script>
