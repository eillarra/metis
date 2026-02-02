<template>
  <full-dialog
    v-if="obj"
    :title="textType ? (locale === 'en' ? textType.title.en : textType.title.nl) : ''"
    :icon="iconNotes"
  >
    <template #menu>
      <q-list dense class="q-mt-xs">
        <q-item-label header>Content</q-item-label>
        <q-item clickable @click="tab = 'nl'" :active="tab == 'nl'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconTranslate" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>Nederlands</q-item-section>
        </q-item>
        <q-item clickable @click="tab = 'en'" :active="tab == 'en'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconTranslate" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>English</q-item-section>
        </q-item>
      </q-list>
    </template>
    <template #page>
      <q-tab-panels v-model="tab" class="q-pb-lg">
        <q-tab-panel name="nl">
          <q-input v-model="obj.title_nl" dense :label="$t('field.title')" class="q-mb-md col-12 col-md-8" />
          <markdown-toast-editor v-model="obj.text_nl" />
        </q-tab-panel>
        <q-tab-panel name="en">
          <q-input v-model="obj.title_en" dense :label="$t('field.title')" class="q-mb-md col-12 col-md-8" />
          <markdown-toast-editor v-model="obj.text_en" />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <dialog-footer>
        <template #left>
          <q-btn
            @click="deleteText"
            unelevated
            outline
            color="red"
            :label="$t('form.text_entry.delete')"
            :disable="!obj.id"
          />
        </template>
        <q-btn
          v-if="obj.id"
          @click="preview"
          unelevated
          outline
          color="ugent"
          :icon="iconEye"
          :label="$t('form.preview_random')"
        />
        <q-btn
          v-if="obj.id"
          @click="updateText"
          unelevated
          color="ugent"
          :label="$t('form.text_entry.save')"
          :disable="!obj.title_en || !obj.title_nl || !obj.text_en || !obj.text_nl"
        />
        <q-btn
          v-else
          @click="createText"
          unelevated
          color="ugent"
          :label="$t('form.text_entry.save')"
          :disable="!obj.title_en || !obj.title_nl || !obj.text_en || !obj.text_nl"
        />
      </dialog-footer>
    </template>
  </full-dialog>

  <q-dialog v-model="previewVisible" position="bottom">
    <full-dialog :title="tab === 'en' ? obj.title_en : obj.title_nl" :icon="iconEye" class="small" hide-drawer>
      <template #page>
        <div class="q-pa-lg">
          <div v-if="previewLoading" class="flex flex-center" style="min-height: 200px">
            <q-spinner color="ugent" size="3em" />
          </div>
          <markdown-toast-viewer v-else :source-text="previewText" model-value="" />
        </div>
      </template>
    </full-dialog>
  </q-dialog>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { useStore } from '@/apps/educationOffice/store';
import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import DialogFooter from '@/components/DialogFooter.vue';

import FullDialog from '@/components/FullDialog.vue';
import MarkdownToastEditor from '@/components/forms/MarkdownToastEditor.vue';
import MarkdownToastViewer from '@/components/forms/MarkdownToastViewer.vue';

import { iconEye, iconNotes, iconTranslate } from '@/icons';

const { t, locale } = useI18n();

const props = defineProps<{
  modelValue: TextEntry;
  apiEndpoint: ApiEndpoint | null;
  textType: TextEntryType | null;
}>();

const emit = defineEmits(['update:modelValue', 'saved', 'deleted']);

const tab = ref<string>('nl');
const obj = ref<TextEntry>(props.modelValue);
const previewVisible = ref<boolean>(false);
const previewText = ref<string>('');
const previewLoading = ref<boolean>(false);

async function createText() {
  if (!props.apiEndpoint || !obj.value) return;
  await api.post(props.apiEndpoint, obj.value).then((res) => {
    notify.success(t('form.text_entry.create.success'));
    emit('saved', res.data);
  });
}

async function updateText() {
  if (!obj.value) return;
  api.put((obj.value as TextEntry).self, obj.value).then((res) => {
    notify.success(t('form.text_entry.update.saved'));
    emit('saved', res.data);
  });
}

async function deleteText() {
  if (!obj.value) return;
  confirm(t('form.text_entry.confirm_delete'), () => {
    api.delete((obj.value as TextEntry).self).then(() => {
      notify.success(t('form.text_entry.deleted'));
      emit('deleted', obj.value);
    });
  });
}

async function preview() {
  if (!obj.value || !obj.value.id) return;
  previewVisible.value = true;
  previewLoading.value = true;

  const endpoint = (obj.value as TextEntry).self + 'render/';
  const textContent = tab.value === 'en' ? obj.value.text_en : obj.value.text_nl;

  // Prepare payload
  const payload: any = { text_content: textContent };

  // Try to inject random student ID from store if available (for random preview)
  try {
    const store = useStore();
    const { projectStudents } = storeToRefs(store);
    if (projectStudents.value?.length) {
      const student = projectStudents.value[Math.floor(Math.random() * projectStudents.value.length)];
      payload.student_id = student.id;
    }
  } catch (e) {
    // Store might not be available or other error, ignore
  }

  try {
    const res = await api.post(endpoint, payload);
    previewText.value = res.data.rendered_text;
  } catch (e) {
    notify.error('Error rendering preview');
    previewText.value = '';
  } finally {
    previewLoading.value = false;
  }
}
</script>
