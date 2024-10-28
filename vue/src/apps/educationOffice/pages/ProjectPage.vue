<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('project') }} {{ project?.name }}</h3>
    <div class="col"></div>
  </div>
  <div>
    <div class="flex">
      <q-tabs v-model="tab" dense shrink inline-label no-caps align="left">
        <q-tab name="info" label="Info" :icon="iconInfo" />
        <q-tab name="texts" :label="$t('text', 9)" :icon="iconNotes" />
      </q-tabs>
      <q-space />
      <q-tabs v-if="project" v-model="tab" dense shrink inline-label no-caps>
        <q-tab name="updated_by" :icon="iconTimeDashed" class="q-px-none" />
      </q-tabs>
    </div>
    <q-tab-panels v-model="tab">
      <q-tab-panel name="info" class="q-px-none"> - </q-tab-panel>
      <q-tab-panel name="texts" class="q-px-none">
        <texts-view
          :api-endpoint="textsEndpoint"
          :text-types="education?.configuration.project_text_types as TextEntryType[]"
        />
      </q-tab-panel>
      <q-tab-panel name="updated_by" class="q-px-none">
        <updated-by-view v-if="project" :obj="project" />
      </q-tab-panel>
    </q-tab-panels>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';

import { useStore } from '../store';

import UpdatedByView from '@/components/forms/UpdatedByView.vue';
import TextsView from '@/components/rel/TextsView.vue';

import { iconInfo, iconNotes, iconTimeDashed } from '@/icons';

const { education, project } = storeToRefs(useStore());
const tab = ref<string>('texts');

const textsEndpoint = computed<null | ApiEndpoint>(() => {
  if (!project.value) return null;
  return project.value.rel_texts;
});
</script>
