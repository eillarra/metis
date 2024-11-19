<template>
  <q-list v-if="textsToSign.length && signatures !== undefined" bordered>
    <q-item-label header>{{ $t('signature', textsToSign.length) }}</q-item-label>
    <task-item
      v-for="text in textsToSign"
      v-show="!signedTextIds.has(text.id)"
      :key="text.id"
      :icon="iconSignature"
      :title="'Handtekening vereist voor' + text[`title_${$lang}`]"
      @click.prevent="selectedText = text"
      :completed="signedTextIds.has(text.id)"
    />
    <q-dialog v-model="dialogVisible">
      <dialog-form v-if="selectedText" :icon="iconSignature" :title="selectedText[`title_${$lang}`]">
        <template #page>
          <markdown-toast-viewer
            v-model="finalText"
            :source-text="selectedText[`text_${$lang}`]"
            :data="replaceData"
            class="q-px-lg"
          />
        </template>
        <template #footer>
          <div class="text-dark q-pa-lg">
            <q-list class="q-mb-md">
              <q-item tag="label" v-ripple>
                <q-item-section avatar top>
                  <q-checkbox v-model="acceptanceChecked" />
                </q-item-section>
                <q-item-section>
                  <q-item-label>Gelezen en goedgekeurd</q-item-label>
                  <q-item-label class="text-body2">
                    Handtekening - door 'Gelezen en goedgekeurd' aan te vinken en op de knop 'ondertekenen' te klikken
                    onderteken je dit document en erken je uitdrukkelijk dat deze dezelfde juridische waarde heeft en
                    juridisch bindend is op dezelfde manier als een origineel ondertekende versie.
                  </q-item-label>
                </q-item-section>
              </q-item>
            </q-list>
            <div class="flex q-gutter-sm">
              <q-space />
              <q-btn
                @click="signText"
                unelevated
                color="ugent"
                :label="$t('form.sign')"
                :disable="!acceptanceChecked"
              />
            </div>
          </div>
        </template>
      </dialog-form>
    </q-dialog>
  </q-list>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';
import { useStore } from '../store';

import DialogForm from '@/components/forms/DialogForm.vue';
import MarkdownToastViewer from '@/components/forms/MarkdownToastViewer.vue';
import TaskItem from '@/components/tasks/TaskItem.vue';

import { iconSignature } from '@/icons';

const { t } = useI18n();
const store = useStore();

const { education, student, signatures, textsToSign } = storeToRefs(store);

const acceptanceChecked = ref<boolean>(false);
const selectedText = ref<TextEntry | null>(null);
const finalText = ref<string>('');

const dialogVisible = computed<boolean>({
  get() {
    return !!selectedText.value;
  },
  set(value) {
    if (!value) {
      selectedText.value = null;
    }
  },
});

const replaceData = computed(() => ({
  education_name: education.value?.short_name,
  project_academic_year: student.value?.Project?.name,
  block_name: student.value?.Block?.name,
  student_name: student.value?.User?.name,
  student_number: student.value?.number,
}));

const signedTextIds = computed<Set<number>>(() => {
  if (signatures.value === undefined) return new Set();
  return new Set(signatures.value.map((signature) => signature.object_id));
});

async function signText() {
  await api
    .post('/user/student/signatures/', {
      user: student.value?.user,
      object_id: selectedText.value?.id,
      content_type: 34,
      signed_text: finalText.value,
    })
    .then(() => {
      store.fetchSignatures();
      notify.success(t('form.text_entry.signed'));
      selectedText.value = null;
    });
}
</script>
