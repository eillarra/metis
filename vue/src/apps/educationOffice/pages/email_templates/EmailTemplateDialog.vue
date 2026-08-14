<template>
  <full-dialog :icon="iconEmailSettings" :title="`${obj.language.toUpperCase()} / ${obj.code}`">
    <template #menu>
      <q-list :dense="$q.screen.gt.sm" class="q-mt-xs">
        <q-item-label header>{{ $t('place') }}</q-item-label>
        <q-item clickable @click="tab = 'info'" :active="tab == 'info'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconInfo" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>Info</q-item-section>
        </q-item>
        <q-item-label header>{{ $t('other') }}</q-item-label>
        <q-item clickable @click="tab = 'remarks'" :active="tab == 'remarks'" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="hasRemarks ? iconChatBadge : iconChat" size="xs" />
          </q-item-section>
          <q-item-section>{{ $t('remark', 9) }}</q-item-section>
        </q-item>
      </q-list>
    </template>
    <template #page>
      <q-tab-panels v-model="tab" class="q-px-sm">
        <q-tab-panel name="info">
          <div class="row q-col-gutter-sm">
            <readonly-field :label="$t('field.code')" :value="obj.code" class="col-12 col-md-6" />
            <readonly-field
              :label="$t('field.updated_at')"
              :value="formatDate(obj.updated_at)"
              class="col-12 col-md-6 q-mb-sm"
            />
          </div>
          <div class="q-gutter-sm q-mb-md">
            <readonly-field :label="$t('field.description')" :value="obj.description" />
            <q-input v-model="obj.subject" dense :label="$t('field.subject')" />
          </div>
          <email-template-cheat-sheet :project="project" :context-schema="obj.context_schema" class="q-mb-md" />
          <markdown-toast-editor v-if="loaded" v-model="obj.body" />
        </q-tab-panel>
        <q-tab-panel name="remarks">
          <remarks-view :api-endpoint="obj.rel_remarks" :visibility-options="['student']" />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <dialog-footer v-if="tab == 'info'">
        <q-btn @click="preview" unelevated outline color="ugent" :icon="iconEye" :label="$t('form.preview_random')" />
        <form-btn @click="save" :loading="saving" unelevated color="ugent" :label="$t('form.email_template.save')" />
      </dialog-footer>
    </template>
  </full-dialog>

  <q-dialog v-model="previewVisible" position="bottom">
    <full-dialog :title="previewSubject" :icon="iconEye" class="small" hide-drawer>
      <template #page>
        <div class="q-pa-lg">
          <div v-if="previewLoading" class="flex flex-center" style="min-height: 200px">
            <q-spinner color="ugent" size="3em" />
          </div>
          <div v-else>
            <q-banner v-if="previewWarnings.length" class="bg-orange-1 text-orange-9 q-mb-md rounded-borders">
              <template #avatar>
                <q-icon name="sym_o_warning" />
              </template>
              <div class="text-caption">
                <div v-for="w in previewWarnings" :key="w">{{ w }}</div>
              </div>
            </q-banner>
            <markdown-toast-viewer v-model="previewBody" :source-text="previewBody" />
          </div>
        </div>
      </template>
    </full-dialog>
  </q-dialog>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';
import { formatDate } from '@/utils/dates';

import { useStore } from '../../store.js';

import FullDialog from '@/components/FullDialog.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import EmailTemplateCheatSheet from '@/components/forms/EmailTemplateCheatSheet.vue';
import MarkdownToastEditor from '@/components/forms/MarkdownToastEditor.vue';
import MarkdownToastViewer from '@/components/forms/MarkdownToastViewer.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import RemarksView from '@/components/rel/RemarksView.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconChat, iconChatBadge, iconEmailSettings, iconEye, iconInfo } from '@/icons';

const emit = defineEmits(['delete:obj', 'saved']);

const props = defineProps<{
  obj: EmailTemplate;
}>();

const { t } = useI18n();
const store = useStore();
const { education, project } = storeToRefs(store);

const tab = ref<string>('info');
const obj = ref<EmailTemplate>(props.obj);
const loaded = ref<boolean>(!obj.value.id);
const saving = ref<boolean>(false);
const previewVisible = ref<boolean>(false);
const previewSubject = ref<string>('');
const previewBody = ref<string>('');
const previewLoading = ref<boolean>(false);
const previewWarnings = ref<string[]>([]);

const hasRemarks = computed<boolean>(() => (Number(obj.value._tags_dict?.['remarks.count']) || 0) > 0);

function save() {
  if (saving.value) return;

  saving.value = true;

  api
    .put(obj.value.self, {
      ...obj.value,
      education_id: education.value?.id,
    })
    .then((res) => {
      obj.value = res.data;
      store.updateObj('emailTemplate', obj.value);
      notify.success(t('form.email_template.saved'));
    })
    .catch((err) => {
      notify.apiError(err);
    })
    .finally(() => {
      saving.value = false;
    });
}

function preview() {
  if (!obj.value || !obj.value.id) return;
  previewVisible.value = true;
  previewLoading.value = true;

  const endpoint = obj.value.self + 'render/';

  api
    .post(endpoint, {
      subject: obj.value.subject,
      body: obj.value.body,
      project_id: project.value?.id,
    })
    .then((res) => {
      previewSubject.value = res.data.rendered_subject;
      previewBody.value = res.data.rendered_body;
      previewWarnings.value = res.data.warnings || [];
    })
    .catch((err) => {
      notify.error('Error rendering preview: ' + err);
      previewSubject.value = '';
      previewBody.value = '';
      previewWarnings.value = [];
    })
    .finally(() => {
      previewLoading.value = false;
    });
}

onMounted(() => {
  if (obj.value.id) {
    api.get(obj.value.self).then((res) => {
      obj.value = { ...obj.value, ...res.data };
      loaded.value = true;
    });
  }
});
</script>
