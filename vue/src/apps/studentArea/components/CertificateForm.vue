<template>
  <q-card square bordered flat class="q-pa-md">
    <h5 class="q-mt-none q-mb-xs">{{ internship.Place?.name }}</h5>
    <strong>{{ internship.Period?.full_name }}</strong>
    <div class="q-gutter-sm q-mt-md">
      <readonly-field :label="$t('field.start_date')" :value="internship.start_date" />
      <readonly-field :label="$t('field.end_date')" :value="internship.end_date" />
    </div>
    <div v-if="!loading" class="row q-gutter-x-lg q-mt-md">
      <hours-field
        v-if="effectiveHours !== '0:00'"
        v-model="effectiveHours"
        dense
        readonly
        allow-large-hours
        :max-hours="999"
        :label="`${$t('timesheet_effective_hours')} (${$t('logbook').toLowerCase()})`"
        class="col-12"
      />
      <template v-for="option in certificateOptions" :key="option.value">
        <hours-field
          :model-value="certificateData[option.value as string] || '0:00'"
          @update:model-value="(value) => (certificateData[option.value as string] = value || '0:00')"
          dense
          :readonly="submitting"
          allow-large-hours
          :max-hours="999"
          :label="option.label"
          class="col"
        />
      </template>
    </div>
    <div class="row q-gutter-sm q-mt-md">
      <p>
        Totaal: {{ totalHours }}
        <strong v-if="!certificate || !certificate.is_approved" class="text-negative">
          <br />
          Je kan de gegevens van het attest aanpassen. Vergeet niet om het attest te
          <strong>indienen</strong> zodra je klaar bent.<br />
          Zodra de stagebureau het attest heeft goedgekeurd, kan je het downloaden en afdrukken.
        </strong>
      </p>
      <a :href="certificate.url" v-if="certificate && certificate.is_approved" target="_blank">
        <q-icon :name="iconDownload" class="q-mr-sm" />
        Download certificate
      </a>
      <q-space />
      <div>
        <ugent-btn
          v-if="!certificate"
          primary
          label="Submit certificate data"
          :loading="submitting"
          :disable="!isFormValid || submitting"
          @click="createCertificate"
        />
        <ugent-btn
          v-else
          primary
          label="Update certificate data"
          :loading="submitting"
          :disable="!isFormValid || submitting || certificate.is_approved"
          @click="updateCertificate"
        />
      </div>
    </div>
  </q-card>
</template>

<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { notify } from '@/notify';
import { tags_to_dict } from '@/utils/tags.ts';

import UgentBtn from '@/components/UgentBtn.vue';
import HoursField from '@/components/forms/HoursField.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';

import { iconDownload } from '@/icons';

const props = defineProps<{
  internship: Internship;
}>();

const { locale } = useI18n();

const certificate = ref<Certificate | null>(null);
const certificateData = ref<Record<string, string>>({});
const loading = ref(false);
const submitting = ref(false);

const effectiveHours = computed<string>(() => {
  return tags_to_dict(props.internship.tags)['hours.approved'] || '0:00';
});

const certificateOptions = computed<QuasarSelectOption[]>(() => {
  if (!props.internship.Period) return [];
  return (
    props.internship.Period.configuration.certificate_items.map((item: TextEntryType) => ({
      value: item.code,
      label: item.title[locale.value as 'nl' | 'en'] || item.title.nl,
    })) || []
  );
});

// Validate form data - no longer required, always valid
const isFormValid = computed(() => {
  return true; // Allow submission with any values including 0:00
});

// Calculate total hours from all certificate fields including effective hours
const totalHours = computed(() => {
  let totalMinutes = 0;

  // Add effective hours if present
  if (effectiveHours.value && effectiveHours.value !== '0:00') {
    const [hours, minutes] = effectiveHours.value.split(':').map(Number);
    if (!isNaN(hours) && !isNaN(minutes)) {
      totalMinutes += hours * 60 + minutes;
    }
  }

  // Add certificate data hours (including 0:00 values)
  Object.values(certificateData.value).forEach((timeString) => {
    // Treat empty/null values as "0:00"
    const value = timeString || '0:00';
    if (value) {
      const [hours, minutes] = value.split(':').map(Number);
      if (!isNaN(hours) && !isNaN(minutes)) {
        totalMinutes += hours * 60 + minutes;
      }
    }
  });

  const hours = Math.floor(totalMinutes / 60);
  const mins = totalMinutes % 60;
  return `${hours}:${mins.toString().padStart(2, '0')}`;
});

// Initialize certificate data structure
const initializeCertificateData = () => {
  const data: Record<string, string> = {};
  certificateOptions.value.forEach((option) => {
    data[option.value as string] = certificate.value?.data?.[option.value as string] || '0:00';
  });
  certificateData.value = data;
};

// Create new certificate
const createCertificate = async () => {
  submitting.value = true;

  try {
    const response = await api.post(props.internship.rel_certificates, {
      internship_id: props.internship.id,
      data: certificateData.value,
    });

    certificate.value = response.data as Certificate;
    notify.success('Certificate created successfully!');
  } catch (error) {
    notify.error('Failed to create certificate');
  } finally {
    submitting.value = false;
  }
};

// Update existing certificate
const updateCertificate = async () => {
  if (!certificate.value) return;

  submitting.value = true;

  try {
    const response = await api.put(certificate.value.self, {
      data: certificateData.value,
    });

    certificate.value = response.data as Certificate;
    notify.success('Certificate updated successfully!');
  } catch (error) {
    notify.error('Failed to update certificate');
  } finally {
    submitting.value = false;
  }
};

// Load certificate data
onMounted(async () => {
  loading.value = true;

  try {
    const response = await api.get(props.internship.rel_certificates);
    certificate.value = response.data.length === 0 ? null : (response.data[0] as Certificate);
  } catch (error) {
    console.error('Error fetching certificate data:', error);
  } finally {
    loading.value = false;
  }
});

watch(
  [certificateOptions, certificate],
  () => {
    if (certificateOptions.value.length > 0) {
      initializeCertificateData();
    }
  },
  { immediate: true },
);
</script>
