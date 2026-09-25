<template>
  <task-item
    :icon="iconTops"
    :title="questioning.form_definition.title?.[$lang] || 'Tops'"
    :cta="questioning.form_definition.task_cta?.[$lang] || $t(`tasks.student.${questioning.type}.cta`)"
    :deadline="questioning.end_at"
    :completed="response !== undefined"
    @click="openForm"
  >
    <q-dialog v-model="dialogVisible">
      <dialog-form :icon="iconTops" :title="questioning.form_definition.title?.[$lang] || 'Tops'">
        <template #page>
          <div v-if="definition.triage_question" class="q-pt-md">
            <p class="q-px-lg">{{ definition.triage_question[$lang] }}</p>
            <q-option-group
              v-model="mutableTriage"
              :options="[
                { label: 'Ja', value: true },
                { label: 'Nee', value: false },
              ]"
              color="ugent"
              dense
              inline
              class="q-px-lg"
            />
          </div>
          <div v-if="mutableTriage === true && definition.triage_yes" class="q-pa-lg">
            <marked-div :text="definition.triage_yes[$lang]" />
          </div>
          <div v-if="mutableTriage === false" class="q-pt-md">
            <marked-div
              v-if="questioning.form_definition.description?.[$lang]"
              :text="questioning.form_definition.description?.[$lang]"
              class="q-px-lg"
            />
            <div class="q-px-lg q-my-lg q-gutter-y-md">
              <div v-for="num in choices" :key="num">
                <q-select
                  filled
                  dense
                  clearable
                  v-model="mutableTops[num]"
                  use-input
                  input-debounce="0"
                  :label="`#${num + 1}`"
                  :options="options"
                  class="q-mb-sm"
                >
                  <template #option="scope">
                    <q-item v-bind="scope.itemProps">
                      <q-item-section>
                        <q-item-label>{{ scope.opt.label }}</q-item-label>
                        <q-item-label caption>{{ scope.opt.caption }}</q-item-label>
                      </q-item-section>
                      <q-item section side v-if="scope.opt.disable">
                        <q-badge v-if="scope.opt.locationDisabled" color="ugent">Geweest</q-badge>
                        <q-badge v-else-if="scope.opt.disciplineDisabled" color="red">{{
                          scope.opt.disciplines
                        }}</q-badge>
                        <q-icon v-else-if="scope.opt.selected" :name="iconTableBoolTrue" color="green" />
                        <q-icon v-else-if="scope.opt.locationsLimitReached" :name="iconLocationLimit" color="orange" />
                      </q-item>
                    </q-item>
                  </template>
                </q-select>
                <q-input v-if="requireMotivation" dense label="Motivatie" v-model="mutableMotivation[num]" />
              </div>
            </div>
          </div>
        </template>
        <template #footer>
          <dialog-footer>
            <template #left>
              <div v-if="locationsConstraints && locationsConstraints.length">
                <strong>{{ $t('questionings.constraints.tops_locations') }}</strong>
                <p
                  v-for="(constraint, constraintIndex) in locationsConstraints"
                  :key="constraintIndex"
                  class="q-pa-none"
                >
                  - {{ constraint.location_codes.map((code) => locationsMap[code]?.name).join(',') }}:
                  {{ $t('questionings.constraints.max_choices', { count: constraint.limit }) }}
                </p>
              </div>
            </template>
            <q-btn
              @click="save"
              unelevated
              color="ugent"
              :label="response ? $t('form.update') : $t('form.save')"
              :disable="!formIsValid"
            />
          </dialog-footer>
        </template>
      </dialog-form>
    </q-dialog>
  </task-item>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { usePage } from '@inertiajs/vue3';

import { api } from '@/axios';
import { notify } from '@/notify';

import MarkedDiv from '@/components/MarkedDiv.vue';
import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import TaskItem from '@/components/tasks/TaskItem.vue';

import { iconLocationLimit, iconTableBoolFalse, iconTableBoolTrue, iconTops } from '@/icons';

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  modelValue: CustomFormResponse[];
  student: Student;
  questioning: Questioning;
  skipDisciplineIds?: number[];
}>();

const page = usePage();
const { t } = useI18n();

const projectPlaces = ref<ProjectPlace[]>([]);
const dialogVisible = ref<boolean>(false);
const responses = ref<CustomFormResponse[]>(props.modelValue);
const response = ref<TopsFormResponse | undefined>(
  responses.value.find((response) => response.questioning === props.questioning.id) as TopsFormResponse | undefined,
);
const definition: TopsFormDefinition = props.questioning.form_definition as TopsFormDefinition;
const requireMotivation: boolean = definition.require_motivation || false;
const skipPlaceIds = computed<number[]>(() => (page.props.skip_place_ids as number[]) || []);

const mutableTriage = ref<boolean | null>(null);
const mutableTops = ref<ProjectPlaceOption[]>([]);
const mutableMotivation = ref<string[]>([]);
const disciplineCount = computed<number>(() => {
  let disciplines: number[] = [];
  projectPlaces.value.forEach((projectPlace) => {
    if (projectPlace.Disciplines) {
      disciplines = disciplines.concat(projectPlace.Disciplines.map((discipline) => discipline.id));
    }
  });
  return new Set(disciplines).size;
});
const locationsMap = computed<Record<PlaceLocation['code'], PlaceLocation>>(() => {
  return projectPlaces.value.reduce(
    (acc, projectPlace) => {
      if (projectPlace.Place?.Location) {
        acc[projectPlace.Place.Location.code] = projectPlace.Place.Location;
      }
      return acc;
    },
    {} as Record<PlaceLocation['code'], PlaceLocation>,
  );
});
const placeLocationMap = computed<Record<number, PlaceLocation>>(() => {
  return projectPlaces.value.reduce(
    (acc, projectPlace) => {
      if (projectPlace.Place && projectPlace.Place.Location) {
        acc[projectPlace.Place.id] = projectPlace.Place?.Location as PlaceLocation;
      }
      return acc;
    },
    {} as Record<number, PlaceLocation>,
  );
});

const locationsConstraints: TopsLocationsConstraint[] = definition.constraints?.filter(
  (constraint) => constraint.code === 'locations',
) as TopsLocationsConstraint[];
const tops = computed(() =>
  mutableTops.value
    .filter((option: ProjectPlaceOption | null) => option)
    .map((option: ProjectPlaceOption) => option.value),
);

const selectedProjectPlaces = computed<ProjectPlace[]>(() => {
  return projectPlaces.value.filter((projectPlace) => tops.value.includes(projectPlace.id));
});

const projectPlaceOptions = computed<ProjectPlaceOption[]>(() => {
  return projectPlaces.value.map((projectPlace: ProjectPlace) => {
    const preCaption = projectPlace.Place?.Location ? projectPlace.Place?.Location.name + ' / ' : '';
    const postCaption =
      disciplineCount.value > 1
        ? ' / ' + (projectPlace.Disciplines?.map((discipline) => discipline.name).join(' ') || '')
        : '';

    return {
      value: projectPlace.id,
      label: projectPlace.Place?.name as string,
      place_id: projectPlace.Place?.id as number,
      caption: preCaption + projectPlace.Place?.Type?.name + postCaption,
    };
  });
});
const choices = [...Array((props.questioning.form_definition as TopsFormDefinition).num_tops).keys()];
const options = computed(() => {
  return projectPlaceOptions.value.map((option) => {
    const d = props.skipDisciplineIds || [];
    const disciplineDisabled = // TODO: make abstract
      (d.length == 2 && d[0] == 1 && d[1] == 1 && option.caption == 'Klinisch') ||
      (d.length == 2 && d[0] == 2 && d[1] == 2 && option.caption == 'Prothetisch');
    const locationDisabled = skipPlaceIds.value.includes(option.place_id);
    const selected = tops.value.includes(option.value);

    const locationsLimitReached =
      locationsConstraints?.some((constraint) => {
        const placeInTypes = constraint.location_codes.includes(placeLocationMap.value[option.place_id].code);
        if (!placeInTypes) {
          return false;
        }
        const count = selectedProjectPlaces.value.filter(
          (projectPlace) =>
            projectPlace.Place?.Location?.code &&
            constraint.location_codes.includes(projectPlace.Place?.Location?.code),
        ).length;
        return count >= constraint.limit;
      }) || false;

    return {
      ...option,
      disable: selected || disciplineDisabled || locationDisabled || locationsLimitReached,
      selected: selected,
      disciplineDisabled: disciplineDisabled,
      locationDisabled: locationDisabled,
      locationsLimitReached: locationsLimitReached,
    };
  });
});

const formIsValid = computed<boolean>(() => {
  if (mutableTriage.value === true) {
    return true;
  }

  const tops = mutableTops.value.filter((option: ProjectPlaceOption | null) => option);

  if (requireMotivation) {
    return tops.length === definition.num_tops && mutableMotivation.value.length === definition.num_tops;
  } else {
    return tops.length === definition.num_tops;
  }
});

function openForm(): void {
  dialogVisible.value = true;
  if (!projectPlaces.value.length) fetchProjectPlaces();
}

function save(): void {
  type MassagedData = {
    tops: number[] | null;
    motivation?: Record<number, string>;
  };

  let massagedData: MassagedData = {
    tops: null,
  };

  if (mutableTriage.value === false) {
    // remove null values from mutable
    massagedData = {
      tops: mutableTops.value
        .filter((option: ProjectPlaceOption | null): option is ProjectPlaceOption => option !== null)
        .map((option: ProjectPlaceOption) => option.value),
    };

    if (requireMotivation) {
      // convert list of remarks to an object, based on tops order
      // so we combine the tops and motivation lists into one object
      massagedData['motivation'] = mutableMotivation.value.reduce((obj: any, item: string, index: number) => {
        obj[mutableTops.value[index].value] = item;
        return obj;
      }, {});
    }
  }

  if (response.value) {
    api.put(response.value.self, { data: massagedData, questioning: props.questioning.id }).then((res) => {
      const idx = responses.value.findIndex((r) => r.id === res.data.id);
      responses.value[idx] = res.data;
      notify.success(t('form.updated'));
      emit('update:modelValue', responses.value);
    });
  } else {
    api
      .post(props.student.rel_form_responses, { data: massagedData, questioning: props.questioning.id })
      .then((res) => {
        responses.value.push(res.data);
        notify.success(t('form.saved'));
        emit('update:modelValue', responses.value);
      });
  }
}

function updateMutables(res: TopsFormResponse | undefined): void {
  mutableTriage.value = false;

  if (definition.triage_question) {
    mutableTriage.value = res?.data.tops === null ? true : false;
  }

  if (!res || res?.data.tops === null) {
    mutableTops.value = [];
    mutableMotivation.value = [];
    return;
  }

  mutableTops.value = res.data.tops?.map((top: number) => {
    return projectPlaceOptions.value.find((option) => option.value === top) as ProjectPlaceOption;
  });

  const m: string[] = [];

  res?.data.tops?.forEach((id: number) => {
    if (res?.data.motivation && res?.data.motivation[id]) {
      m.push(res?.data.motivation[id]);
    } else {
      m.push('');
    }
  });
}

async function fetchProjectPlaces(): Promise<void> {
  api.get(props.questioning.self + 'options/').then((res) => {
    projectPlaces.value = res.data;
  });
}

watch(
  () => props.modelValue,
  (value) => {
    responses.value = value;
    response.value = value.find((response) => response.questioning === props.questioning.id) as
      TopsFormResponse | undefined;
  },
);

watch([response, projectPlaces], () => {
  updateMutables(response.value);
});
</script>
