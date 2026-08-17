<template>
  <dialog-form :icon="iconAdd" :title="internshipName">
    <template #page>
      <!-- Show assignment details if place is already assigned -->
      <q-stepper v-if="obj.Place" v-model="step" vertical flat color="green" animated>
        <q-step
          :name="1"
          title="Stageplaats is toegekend"
          :icon="iconCheck"
          :active-icon="iconCheck"
          done-color="green"
          done
        >
          <q-list separator>
            <q-item class="q-py-md q-pl-lg q-ml-xs">
              <q-item-section>
                <q-item-label class="text-weight-medium">{{ obj.Place?.name }}</q-item-label>
                <q-item-label
                  v-if="obj.Place?.addresses && obj.Place?.addresses.length > 0"
                  class="text-body2 text-grey-8 q-mt-xs"
                >
                  {{ obj.Place.addresses[0].address }}
                </q-item-label>
              </q-item-section>
            </q-item>
          </q-list>
        </q-step>
      </q-stepper>

      <!-- Show stepper for new assignments -->
      <q-stepper v-else v-model="step" vertical flat color="ugent" animated keep-alive header-nav>
        <q-step :name="1" title="Bestaande stageplaats zoeken" :icon="iconSearch" :active-icon="iconSearch">
          <p>
            Zoek eerst of de gewenste stageplaats al bestaat in het systeem. Je kan zoeken op praktijknaam of
            doktersnaam. Als je een stageplaats vindt, kan je een van de bestaande mentoren selecteren of een nieuwe
            mentor toevoegen. Als je de stageplaats niet vindt, kan je op 'Overslaan' klikken om een nieuwe voor te
            stellen.
          </p>

          <div class="q-gutter-sm">
            <!-- Place Search -->
            <q-input
              v-model="searchQuery"
              dense
              :label="'Zoek stageplaats of dokter'"
              debounce="300"
              @update:model-value="searchPlaces"
              clearable
            >
              <template #prepend>
                <q-icon :name="iconSearch" />
              </template>
            </q-input>

            <!-- Search Results -->
            <div v-if="searchResults.length > 0">
              <q-list separator>
                <q-item v-for="place in searchResults" :key="place.id" class="q-py-md q-pl-lg q-ml-xs">
                  <q-item-section>
                    <q-item-label class="text-weight-medium">{{ place.name }}</q-item-label>

                    <!-- Show up to 2 addresses -->
                    <template v-if="place.addresses && place.addresses.length > 0">
                      <q-item-label
                        v-for="(address, index) in place.addresses.slice(0, 2)"
                        :key="index"
                        class="text-body2 text-grey-8 q-mt-xs"
                      >
                        {{ address }}
                      </q-item-label>
                    </template>

                    <!-- Multiple Mentors -->
                    <div v-if="place.mentors && place.mentors.length > 0" class="q-mt-sm">
                      <div class="row q-gutter-sm">
                        <q-card
                          v-for="mentor in place.mentors"
                          :key="mentor.id"
                          flat
                          square
                          clickable
                          class="col-auto mentor-card cursor-pointer"
                          :class="{
                            'bg-green text-white': isSelectedMentor(place.id, mentor.id),
                            'bg-grey-2': !isSelectedMentor(place.id, mentor.id),
                          }"
                          @click="selectExistingPlaceMentor(place, mentor)"
                        >
                          <q-card-section class="q-pa-sm">
                            <div class="row items-center no-wrap">
                              <q-icon
                                :name="isSelectedMentor(place.id, mentor.id) ? iconCheckbox : iconCheckboxOutline"
                                :color="isSelectedMentor(place.id, mentor.id) ? 'white' : undefined"
                                size="sm"
                                class="q-ml-xs q-mr-sm"
                              />
                              <div class="col q-pr-sm">
                                <div class="text-weight-bold text-body2">{{ mentor.name }}</div>
                                <div
                                  class="text-body2"
                                  :class="isSelectedMentor(place.id, mentor.id) ? 'text-white' : 'text-grey-8'"
                                >
                                  {{ mentor.email }}
                                </div>
                              </div>
                            </div>
                          </q-card-section>
                        </q-card>

                        <!-- Option to add new mentor to existing place -->
                        <q-card
                          flat
                          square
                          clickable
                          class="col-auto cursor-pointer bg-blue-1 text-blue-8"
                          @click="selectExistingPlaceNewMentor(place)"
                        >
                          <q-card-section class="q-pa-xs full-height flex items-center justify-center">
                            <q-icon :name="iconAdd" size="sm" />
                          </q-card-section>
                        </q-card>
                      </div>
                    </div>
                  </q-item-section>
                </q-item>
              </q-list>
            </div>

            <!-- Loading Message -->
            <div v-else-if="searchLoading" class="q-mt-sm text-grey-6 flex items-center">
              <q-spinner size="16px" class="q-mr-sm" />
              Zoeken naar stageplaatsen...
            </div>

            <!-- No Results Message -->
            <div v-else-if="searchQuery && searchResults.length === 0 && !searchLoading" class="q-mt-sm text-grey-6">
              Geen resultaten gevonden voor "{{ searchQuery }}"
            </div>
          </div>

          <q-stepper-navigation class="flex">
            <q-btn
              unelevated
              @click="step = 2"
              color="blue-1"
              text-color="ugent"
              :label="$t('form.skip')"
              :disable="!!selectedPlace && !!selectedMentor"
            />
            <q-space />
            <q-btn
              unelevated
              @click="proposeExistingPlace"
              color="ugent"
              label="Selecteer stageplaats"
              :disable="!selectedPlace || !selectedMentor"
            />
          </q-stepper-navigation>
        </q-step>

        <q-step
          :name="2"
          title="Nieuwe stageplaats voorstellen"
          :icon="iconPlace"
          :active-icon="iconPlace"
          class="q-mb-xl"
        >
          <p>
            Voeg de contactgegevens toe van de huisarts die je mentor zal zijn. Deze gegevens zullen gebruikt worden om
            een account aan te maken, dus zorg ervoor dat het emailadres correct is.
          </p>
          <div class="q-gutter-sm q-mt-sm">
            <q-input v-model="formData.place_contact_name" dense :label="$t('contact')" />
            <q-input v-model.trim="formData.place_contact_email" dense :label="$t('field.email')" type="email" />
            <q-input v-model="formData.place_contact_phone_number" dense :label="$t('field.phone_number')" type="tel" />
            <p class="q-mt-lg q-mb-sm">
              Indien de arts een andere naam heeft voor zijn/haar praktijk, gelieve deze hier aan te geven:
            </p>
            <q-input v-model="formData.place_name" dense :label="$t('place')" />
            <q-input v-model="formData.place_address" dense :label="$t('address')" />

            <!-- Warning for potential duplicates -->
            <q-banner v-if="potentialDuplicates.length > 0" class="bg-orange-1 text-dark q-mt-md">
              <template #avatar>
                <q-icon name="warning" color="orange" />
              </template>
              <div class="text-subtitle2">Let op: Mogelijke dubbele plaatsen</div>
              <div class="text-body2 q-mt-xs">
                We hebben vergelijkbare stageplaatsen gevonden. Controleer of een van deze overeenkomt met jouw
                voorstel:
              </div>
              <q-list class="q-mt-sm">
                <q-item v-for="dup in potentialDuplicates" :key="dup.id" dense>
                  <q-item-section>
                    <q-item-label caption>{{ dup.name }}</q-item-label>
                    <q-item-label caption v-if="dup.address">{{ dup.address }}</q-item-label>
                  </q-item-section>
                </q-item>
              </q-list>
            </q-banner>
          </div>
        </q-step>
      </q-stepper>
    </template>
    <template #footer>
      <dialog-footer v-if="step == 2">
        <template #left>
          <q-btn unelevated @click="step = 1" color="blue-1" text-color="ugent" :label="$t('form.back')" />
        </template>
        <q-btn
          unelevated
          @click="proposeNewPlace"
          color="ugent"
          :label="$t('form.internship.propose_place')"
          :disable="!formData.place_contact_name || !formData.place_contact_email"
          :loading="sending"
        />
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios.ts';
import { notify } from '@/notify';

import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';

import { iconAdd, iconPlace, iconSearch, iconCheckbox, iconCheckboxOutline, iconCheck } from '@/icons';
import { useStore } from '../../store.js';

const { t } = useI18n();
const store = useStore();

const props = defineProps<{
  obj: Internship;
}>();

const emit = defineEmits<{
  saved: [internship: Internship];
  'create:obj': [internship: Internship];
}>();

const obj = ref<Internship>(props.obj);
const internshipName = computed<string>(() => `${obj.value.Student?.User?.name} - (${obj.value.Discipline?.name})`);

const step = ref(1);
const searchQuery = ref('');
const searchResults = ref<any[]>([]);
const searchLoading = ref<boolean>(false);
const selectedPlace = ref<any>(null);
const selectedMentor = ref<any>(null);
const potentialDuplicates = ref<any[]>([]);
const sending = ref<boolean>(false);

const formData = ref({
  internship_id: props.obj.id,
  place_name: '',
  place_contact_name: '',
  place_contact_email: '',
  place_contact_phone_number: '',
  place_address: '',
});

// Watch form data changes to check for potential duplicates
watch(
  [() => formData.value.place_name, () => formData.value.place_address, () => formData.value.place_contact_email],
  () => {
    if (formData.value.place_name || formData.value.place_address) {
      setTimeout(() => checkForPotentialDuplicates(), 500);
    }
  },
);

async function searchPlaces() {
  if (!searchQuery.value || searchQuery.value.length < 2) {
    searchResults.value = [];
    searchLoading.value = false;
    selectedPlace.value = null;
    return;
  }

  searchLoading.value = true;

  try {
    const response = await api.get('/user/student/preplanned-internships/search_places/', {
      params: { q: searchQuery.value, education: store.education?.code },
    });
    searchResults.value = response.data.results || [];
    selectedPlace.value = null;
  } catch (error) {
    console.error('Error searching places:', error);
    searchResults.value = [];
    selectedPlace.value = null;
  } finally {
    searchLoading.value = false;
  }
}

async function checkForPotentialDuplicates() {
  // Simple client-side check - could be enhanced with server-side duplicate detection
  if (searchQuery.value) {
    return; // Don't show duplicates if actively searching
  }

  potentialDuplicates.value = []; // Reset for now - server-side duplicate detection would be better
}

function isSelectedMentor(placeId: number, mentorId: number): boolean {
  return selectedPlace.value?.id === placeId && selectedMentor.value?.id === mentorId;
}

function selectExistingPlaceMentor(place: any, mentor: any) {
  selectedPlace.value = place;
  selectedMentor.value = mentor;
}

function selectExistingPlaceNewMentor(place: any) {
  selectedPlace.value = place;
  selectedMentor.value = null; // Signal that we want to add new mentor
  // Populate form data for new mentor but keep place info
  formData.value.place_name = place.name;
  // Use first address from addresses array, fallback to legacy address field
  formData.value.place_address = place.addresses && place.addresses.length > 0 ? place.addresses[0] : '';
  step.value = 2; // Go to step 2 to add new mentor details
}

function proposeExistingPlace() {
  if (!selectedPlace.value || !selectedMentor.value) return;

  sending.value = true;

  // Use the existing place and selected mentor
  const data = {
    internship_id: formData.value.internship_id,
    place_id: selectedPlace.value.id,
    mentor_id: selectedMentor.value.id, // Use selected mentor
  };

  api
    .post('/user/student/preplanned-internships/', data)
    .then((res) => {
      notify.success(t('form.internship.saved'));
      obj.value = res.data;
      emit('saved', res.data); // Notify parent component
      emit('create:obj', res.data); // For DataTable compatibility

      // Clear search results and reset form state
      searchResults.value = [];
      searchQuery.value = '';
      selectedPlace.value = null;
      selectedMentor.value = null;
    })
    .catch((error) => {
      console.error('Error proposing place:', error);
      const message = error.response?.data?.detail || error.response?.data?.error;
      if (message) {
        notify.error(Array.isArray(message) ? message.join(' ') : message);
      } else {
        notify.error(t('form.internship.error_proposing_place'));
      }
    })
    .finally(() => {
      sending.value = false;
    });
}

function proposeNewPlace() {
  sending.value = true;

  if (!formData.value.place_name) {
    formData.value.place_name = `Praktijk ${formData.value.place_contact_name}`;
  }

  api
    .post('/user/student/preplanned-internships/', formData.value)
    .then((res) => {
      notify.success(t('form.internship.saved'));
      obj.value = res.data;
      emit('saved', res.data); // Notify parent component
      emit('create:obj', res.data); // For DataTable compatibility

      // Clear search results and reset form state
      searchResults.value = [];
      searchQuery.value = '';
      selectedPlace.value = null;
      selectedMentor.value = null;
      step.value = 1; // Go back to step 1
    })
    .catch((error) => {
      console.error('Error proposing place:', error);
      const message = error.response?.data?.detail || error.response?.data?.error;
      if (message) {
        notify.error(Array.isArray(message) ? message.join(' ') : message);
      } else {
        notify.error(t('form.internship.error_proposing_place'));
      }
    })
    .finally(() => {
      sending.value = false;
    });
}
</script>

<style scoped>
.mentor-card .text-body2 {
  line-height: 1.1;
}
</style>
