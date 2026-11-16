<template>
  <full-dialog :icon="iconQuestioning" :title="formTitle" :subtitle="subtitle" class="small" hide-drawer>
    <template #page>
      <div class="q-px-lg">
        <custom-form-fields
          v-model="mutable"
          :definition="definition"
          :description="displayDescription"
          :lang="displayLang"
          @update:is-valid="formIsValid = $event"
          @update:pending-fields="pendingFields = $event"
        />
      </div>
    </template>
    <template #footer>
      <dialog-footer>
        <template #left>
          <div class="text-grey-8 text-caption">
            <div v-if="!preview && pendingFields.length && pendingFields.length < 5">
              <span class="bg-yellow-2">{{ $t('form.pending_fields') }}:</span><br />
              <ul>
                <li v-for="field in pendingFields" :key="field" class="ellipsis">{{ field }}</li>
              </ul>
            </div>
          </div>
        </template>
        <form-btn
          @click="save"
          :loading="saving"
          unelevated
          color="orange"
          :label="preview ? 'Preview' : existingResponse ? $t('form.update') : $t('form.save')"
          :disable="preview || !formIsValid"
        />
      </dialog-footer>
    </template>
  </full-dialog>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';
import { useFormDefinition } from '@/composables/questionings';
import { replaceQuestioningPlacesPdf } from '@/utils/questionings';

import FullDialog from '../FullDialog.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import FormBtn from '../buttons/FormBtn.vue';
import CustomFormFields from './CustomFormFields.vue';

import { iconQuestioning } from '@/icons';

const { t, locale } = useI18n();

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  apiEndpoint: ApiEndpoint;
  questioning: Questioning;
  modelValue: CustomFormResponse[];
  addressesApiEndpoint?: ApiEndpoint;
  subtitle?: string | undefined;
  preview?: boolean;
  previewLang?: string;
}>();

const saving = ref(false);
const formIsValid = ref(false);
const pendingFields = ref<string[]>([]);
const responses = ref<CustomFormResponse[]>(props.modelValue);
const definition = computed(() => props.questioning.form_definition as CustomFormDefinition);
const mutable = ref<CustomFormData>(
  props.modelValue.find((response) => response.questioning === props.questioning.id)?.data || ({} as CustomFormData),
);

// Use preview language if provided, otherwise use global locale
const displayLang = computed(() => props.previewLang || locale.value);

// Use composable for translated fields
const { formTitle, formDescription } = useFormDefinition(definition, displayLang);

// Resolve the places-PDF token before Markdown renders the link.
const displayDescription = computed<string | null>(() =>
  replaceQuestioningPlacesPdf(formDescription.value, props.questioning.places_pdf),
);

const existingResponse = computed<CustomFormResponse | undefined>(() => {
  return responses.value.find((response) => response.questioning === props.questioning.id);
});

function save(): void {
  saving.value = true;
  if (existingResponse.value) {
    api
      .put(existingResponse.value.self, { data: mutable.value, questioning: existingResponse.value.questioning })
      .then((res) => {
        const idx = responses.value.findIndex((r) => r.id === res.data.id);
        responses.value[idx] = res.data;
        notify.success(t('form.updated'));
        emit('update:modelValue', responses.value);
      })
      .finally(() => {
        saving.value = false;
      });
  } else {
    api
      .post(props.apiEndpoint, { data: mutable.value, questioning: props.questioning.id })
      .then((res) => {
        responses.value.push(res.data);
        notify.success(t('form.saved'));
        emit('update:modelValue', responses.value);
      })
      .finally(() => {
        saving.value = false;
      });
  }
}
</script>
