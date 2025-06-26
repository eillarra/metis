<template>
  <files-read-only-view :files="files">
    <template #title>
      <h3 class="text-ugent col-12 col-md-3 q-mb-lg">{{ $t('document', 9) }}</h3>
    </template>
  </files-read-only-view>
  <files-read-only-view :files="[]" :autoFiles="autoFiles" class="q-mt-xl">
    <template #title>
      <h4 class="col-12 col-md-3 q-mt-none q-mb-lg">{{ $t('my_signature', 9) }}</h4>
    </template>
  </files-read-only-view>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import { usePage } from '@inertiajs/vue3';

import { useStore } from '../../store.js';

import FilesReadOnlyView from '@/components/rel/FilesReadOnlyView.vue';

const page = usePage();

const { signatures, textsToSign } = storeToRefs(useStore());

const files = computed<RelatedFile[]>(() => (page.props?.files as RelatedFile[]) || []);

const autoFiles = computed<AutoFile[]>(() => {
  if (!textsToSign.value || !signatures.value) return [];
  return textsToSign.value
    .map((text: TextEntry) => {
      const signature = signatures.value?.find((s: Signature) => s.object_id === text.id) || undefined;
      if (!signature) return undefined;
      return {
        url: signature.url,
        description: text.title_nl,
        tags: [],
      } as unknown as AutoFile;
    })
    .filter((file): file is AutoFile => file !== undefined);
});
</script>
