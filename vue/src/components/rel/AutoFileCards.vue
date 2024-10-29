<template>
  <div v-for="autoFile in autoFiles" :key="autoFile.url" class="col-12 col-sm-4 col-md-2">
    <file-card :title="autoFile.description" class="column full-height">
      <template #badges>
        <q-badge outline :ripple="false" dense color="grey-8" class="text-caption">
          <q-icon :name="iconRobot" class="q-mr-xs" />auto
        </q-badge>
        <visibility-badges v-if="!hideVisibilityBadges" :tags="autoFile.tags" />
      </template>
      <template #actions>
        <q-btn flat round :href="autoFile.url" target="_blank" :icon="iconDownload" :size="btnSize || '13px'" />
      </template>
    </file-card>
  </div>
</template>

<script lang="ts" setup>
import FileCard from '@/components/FileCard.vue';
import VisibilityBadges from '@/components/forms/VisibilityBadges.vue';

import { iconRobot, iconDownload } from '@/icons';

defineProps<{
  autoFiles: AutoFile[];
  btnSize?: string;
  hideVisibilityBadges?: boolean;
}>();
</script>
