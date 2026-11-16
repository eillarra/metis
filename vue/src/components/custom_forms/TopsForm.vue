<template>
  <dialog-form :icon="iconQuestioning" :title="formTitle">
    <template #page>
      <div v-if="triageQuestion" class="q-mt-lg q-px-lg">
        <p>{{ triageQuestion }}</p>
        <q-option-group
          v-model="mutableTriage"
          :options="[
            { label: 'Ja', value: true },
            { label: 'Nee', value: false },
          ]"
          color="ugent"
          dense
          inline
        />
        <q-separator class="q-mt-lg" />
      </div>
      <div v-show="!mutableTriage" class="q-px-lg">
        <marked-div v-if="displayDescription" :text="displayDescription" class="q-my-lg" />
        <div class="q-my-lg q-gutter-y-md">
          <div v-for="num in choices" :key="num">
            <q-select
              filled
              dense
              clearable
              v-model="mutableTops[num]"
              use-input
              input-debounce="0"
              :label="`#${num + 1}`"
              :options="filteredOptions"
              @filter="filterFn"
              class="q-mb-sm"
            >
              <template #option="scope">
                <q-item v-bind="scope.itemProps">
                  <q-item-section>
                    <q-item-label>{{ scope.opt.label }}</q-item-label>
                    <q-item-label caption>{{ scope.opt.caption }}</q-item-label>
                  </q-item-section>
                  <q-item section side v-if="scope.opt.disable">
                    <q-icon v-if="scope.opt.locationDisabled" :name="iconPreviouslySelected" color="orange" />
                    <q-badge v-else-if="scope.opt.disciplineDisabled" color="red">{{ scope.opt.disciplines }}</q-badge>
                    <q-icon v-else-if="scope.opt.selected" :name="iconTableBoolTrue" color="green" />
                    <q-icon v-else-if="scope.opt.locationsLimitReached" :name="iconLocationLimit" color="orange" />
                  </q-item>
                </q-item>
              </template>
            </q-select>
            <q-input
              v-if="requireMotivation"
              dense
              :label="`Motivatie #${num + 1}`"
              v-model="mutableMotivation[num]"
              class="q-ml-xl"
            />
          </div>
        </div>
      </div>
    </template>
    <template #footer>
      <div class="row q-mt-lg q-mx-lg q-mb-sm text-dark">
        <div class="col-12 col-md">
          <div v-if="locationsConstraints && locationsConstraints.length">
            <strong>{{ $t('questionings.constraints.tops_locations') }}</strong>
            <p v-for="constraint in locationsConstraints" :key="constraint.location_codes.join(',')" class="q-pa-none">
              - {{ constraint.location_codes.map((code) => locationsMap[code]?.name).join(', ') }}:
              {{ $t('questionings.constraints.max_choices', { count: constraint.limit }) }}
            </p>
          </div>
        </div>
        <div class="col-12 col-md"></div>
      </div>
      <div class="flex q-gutter-sm q-pa-lg ugent__footer-btns bg-white">
        <q-space />
        <form-btn
          @click="save"
          :loading="saving"
          unelevated
          color="orange"
          :label="preview ? 'Preview' : existingResponse ? $t('form.update') : $t('form.save')"
          :disable="preview || !formIsValid"
        />
      </div>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';
import { useFormDefinition, useTopsOptions } from '@/composables/questionings';
import { replaceQuestioningPlacesPdf } from '@/utils/questionings';

import MarkedDiv from '../MarkedDiv.vue';
import DialogForm from '../forms/DialogForm.vue';
import FormBtn from '../buttons/FormBtn.vue';

import { iconLocationLimit, iconPreviouslySelected, iconQuestioning, iconTableBoolTrue } from '@/icons';

const { t, locale } = useI18n();

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  apiEndpoint: ApiEndpoint;
  questioning: Questioning;
  modelValue: CustomFormResponse[];
  projectPlaces: ProjectPlace[];
  skipPlaceIds: number[] | null;
  skipDisciplineIds: number[] | null;
  preview?: boolean;
  previewLang?: string;
}>();

// Form definition and display language
const definition = computed(() => props.questioning.form_definition as TopsFormDefinition);
const displayLang = computed(() => props.previewLang || locale.value);

// Use composables for translated fields and options
const { formTitle, formDescription, triageQuestion } = useFormDefinition(definition, displayLang);

// Resolve the places-PDF token before Markdown renders the link.
const displayDescription = computed<string | null>(() =>
  replaceQuestioningPlacesPdf(formDescription.value, props.questioning.places_pdf),
);

const projectPlacesRef = computed(() => props.projectPlaces);
const skipPlaceIdsRef = computed(() => props.skipPlaceIds || []);
const skipDisciplineIdsRef = computed(() => props.skipDisciplineIds);

// Local state
const choices = [...Array(definition.value.num_tops).keys()];
const saving = ref(false);
const responses = ref<CustomFormResponse[]>(props.modelValue);
const mutableTriage = ref<boolean | null>(null);
const mutableTops = ref<ProjectPlaceOption[]>([]);
const mutableMotivation = ref<string[]>([]);

const requireMotivation = computed(() => definition.value.require_motivation || false);

const tops = computed(() =>
  mutableTops.value
    .filter((option: ProjectPlaceOption | null) => option)
    .map((option: ProjectPlaceOption) => option.value),
);

// Use composable for TOPS options with constraint checking
const { options, locationsMap, locationsConstraints } = useTopsOptions(
  projectPlacesRef,
  tops,
  definition,
  skipPlaceIdsRef,
  skipDisciplineIdsRef,
);

const filterText = ref('');
const filteredOptions = computed(() => {
  const needle = filterText.value.toLowerCase();
  if (!needle) return options.value;
  return options.value.filter((v: ProjectPlaceOption) => v.label.toLowerCase().indexOf(needle) > -1);
});

function filterFn(val: string, update: (callback: () => void) => void) {
  update(() => {
    filterText.value = val;
  });
}

// Computed for finding existing response
const response = computed<TopsFormResponse | undefined>(() => {
  return responses.value.find((r) => r.questioning === props.questioning.id) as TopsFormResponse | undefined;
});

const existingResponse = computed<CustomFormResponse | undefined>(() => {
  return responses.value.find((r) => r.questioning === props.questioning.id);
});

const formIsValid = computed<boolean>(() => {
  if (mutableTriage.value === true) {
    return true;
  }

  const selectedTops = mutableTops.value.filter((option: ProjectPlaceOption | null) => option);

  if (requireMotivation.value) {
    return (
      selectedTops.length === definition.value.num_tops && mutableMotivation.value.length === definition.value.num_tops
    );
  }
  return selectedTops.length === definition.value.num_tops;
});

// Need projectPlaceOptions for updateMutables
const projectPlaceOptions = computed<ProjectPlaceOption[]>(() => {
  return options.value.map((opt) => ({
    value: opt.value,
    label: opt.label,
    place_id: opt.place_id,
    caption: opt.caption,
    disciplines: opt.disciplines,
  }));
});

function save(): void {
  saving.value = true;
  let massagedData: Record<string, unknown>;

  if (mutableTriage.value === true) {
    massagedData = { tops: null };
  } else {
    massagedData = {
      tops: mutableTops.value
        .filter((option: ProjectPlaceOption | null) => option)
        .map((option: ProjectPlaceOption) => option.value),
    };

    if (requireMotivation.value) {
      massagedData.motivation = mutableMotivation.value.reduce(
        (obj: Record<number, string>, item: string, index: number) => {
          obj[mutableTops.value[index].value] = item;
          return obj;
        },
        {},
      );
    }
  }

  if (existingResponse.value) {
    api
      .put(existingResponse.value.self, { data: massagedData, questioning: existingResponse.value.questioning })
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
      .post(props.apiEndpoint, { data: massagedData, questioning: props.questioning.id })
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

function updateMutables(res: TopsFormResponse | undefined): void {
  if (!res) {
    mutableTops.value = [];
    mutableMotivation.value = [];
    return;
  }

  if (definition.value.triage_question) {
    mutableTriage.value = res.data.tops === null;
  }

  if (res.data.tops === null) {
    mutableTops.value = [];
    mutableMotivation.value = [];
    return;
  }

  mutableTops.value = res.data.tops.map((top: number) => {
    return projectPlaceOptions.value.find((option) => option.value === top) as ProjectPlaceOption;
  });

  const m: string[] = [];
  res.data.tops.forEach((id: number) => {
    m.push(res.data.motivation?.[id] || '');
  });
  mutableMotivation.value = m;
}

watch(response, (val) => {
  updateMutables(val);
});

onMounted(() => {
  if (response.value) updateMutables(response.value);
});
</script>
