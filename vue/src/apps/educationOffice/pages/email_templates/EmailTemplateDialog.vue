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
          <markdown-toast-editor v-if="obj.body" v-model="obj.body" />
        </q-tab-panel>
        <q-tab-panel name="remarks">
          <remarks-view :api-endpoint="obj.rel_remarks" :visibility-options="['student']" />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <div v-if="tab == 'info'" class="flex q-gutter-sm q-pa-lg">
        <form-btn @click="save" :loading="saving" unelevated color="ugent" :label="$t('form.email_template.save')" />
      </div>
    </template>
  </full-dialog>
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
import MarkdownToastEditor from '@/components/forms/MarkdownToastEditor.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import RemarksView from '@/components/rel/RemarksView.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconChat, iconChatBadge, iconEmailSettings, iconInfo } from '@/icons';

const emit = defineEmits(['delete:obj']);

const props = defineProps<{
  obj: EmailTemplate;
}>();

const { t } = useI18n();
const store = useStore();
const { education } = storeToRefs(store);

const tab = ref<string>('info');
const obj = ref<EmailTemplate>(props.obj);
const saving = ref<boolean>(false);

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

onMounted(() => {
  if (obj.value.id) {
    api.get(obj.value.self).then((res) => {
      obj.value = { ...obj.value, ...res.data };
    });
  }
});
</script>
