<template>
  <div>
    <q-icon
      @click.stop="dialogVisible = true"
      :name="icon"
      :color="iconColor || 'dark'"
      :size="iconSize"
      class="cursor-pointer"
    />
    <q-dialog v-model="dialogVisible">
      <dialog-form :title="title || $t('document', 9)" :icon="icon">
        <template #page>
          <div class="q-py-sm q-px-lg">
            <files-view
              :api-endpoint="apiEndpoint"
              :type-options="typeOptions"
              :visibility-options="visibilityOptions"
              card-cols="col-6 col-sm-4"
            >
              <template #title />
            </files-view>
          </div>
        </template>
      </dialog-form>
    </q-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';

import DialogForm from '@/components/forms/DialogForm.vue';
import FilesView from './FilesView.vue';

defineProps<{
  apiEndpoint: ApiEndpoint;
  typeOptions?: FileTypeOption[];
  visibilityOptions?: string[];
  icon: string;
  iconColor?: string;
  iconSize?: string;
  title?: string;
}>();

const dialogVisible = ref<boolean>(false);
</script>
