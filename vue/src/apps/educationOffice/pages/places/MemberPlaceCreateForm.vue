<template>
  <dialog-form :icon="iconPlace" :title="$t('add_member_places')" small>
    <template #page>
      <div class="q-pa-lg q-gutter-md">
        <p class="text-body1 q-mb-none">{{ $t('member_places_intro') }}</p>
        <api-autocomplete v-model="selected" multiple clearable :data-source="educationPlaces" :mapper="placeMapper" />
        <p v-if="!availablePlaces.length" class="text-body2 text-grey-7 q-mb-none">
          {{ $t('no_member_places_available') }}
        </p>
      </div>
    </template>
    <template #footer>
      <dialog-footer>
        <form-btn
          unelevated
          color="ugent"
          :label="$t('form.add')"
          :loading="processing"
          :disable="!selected.length || processing"
          @click="add"
        />
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';
import type { AxiosError } from 'axios';

import { notify } from '@/notify';
import { get_member_place_options } from '@/utils/places';
import { useStore } from '../../store.js';

import ApiAutocomplete from '@/components/forms/ApiAutocomplete.vue';
import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import { iconPlace } from '@/icons';

const emit = defineEmits<{
  'create:obj': [];
}>();

const props = defineProps<{
  parent?: Place;
}>();

const { t } = useI18n();
const store = useStore();
const { education, educationPlaces } = storeToRefs(store);

const selected = ref<QuasarAutocompleteOption[]>([]);
const processing = ref<boolean>(false);

const availablePlaces = computed(() => {
  if (!props.parent) {
    return [];
  }

  return get_member_place_options(
    educationPlaces.value,
    props.parent.id,
    (props.parent.children || []).map((child) => child.id),
  );
});

function placeMapper(data: ApiObject[]) {
  const availableIds = new Set(availablePlaces.value.map((option) => option.value));

  return data
    .filter((obj) => availableIds.has(obj.id))
    .map((obj) => {
      const place = obj as Place;
      const type = education.value?.place_types.find((candidate) => candidate.id === place.type);

      return {
        id: place.id,
        name: place.name,
        caption: type?.name || '-',
      };
    });
}

async function add() {
  if (!props.parent || !selected.value.length || processing.value) {
    return;
  }

  processing.value = true;
  try {
    await store.setUmbrellaMembers(props.parent, {
      add: selected.value.map((place) => place.id as number),
      remove: [],
    });
    notify.success(t('form.place.saved'));
    emit('create:obj');
  } catch (error) {
    notify.apiError(error as AxiosError);
  } finally {
    processing.value = false;
  }
}
</script>
