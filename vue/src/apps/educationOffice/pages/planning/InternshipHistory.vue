<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h4 class="col-12 col-md-3 q-mt-none q-mb-none">
      {{ $t('track') }}
    </h4>
  </div>
  <q-timeline color="secondary">
    <template v-for="internship in internshipHistory" :key="internship.id">
      <q-timeline-entry
        :color="
          {
            preplanning: 'grey',
            concept: 'grey',
            definitive: 'positive',
            cancelled: 'red',
            unsuccessful: 'orange',
          }[internship.status] || 'grey'
        "
        :icon="
          internship.id === props.currentInternshipId
            ? {
                preplanning: undefined,
                concept: undefined,
                definitive: iconCheck,
                cancelled: iconNotifyError,
                unsuccessful: iconNotifyWarning,
              }[internship.status] || undefined
            : undefined
        "
      >
        <template #subtitle>
          <div class="flex items-center text-dark">
            <h6 class="text-body1 text-weight-bold q-ma-none q-mr-md">{{ internship.Period?.full_name }}</h6>
            <remarks-dialog
              :api-endpoint="internship.rel_remarks"
              :title="internship.Period?.full_name"
              :icon="Number(internship._tags_dict?.['remarks.count']) || 0 ? iconChatBadge : iconChat"
              :icon-color="Number(internship._tags_dict?.['remarks.count']) || 0 ? 'dark' : 'grey'"
              icon-size="18px"
            />
          </div>
        </template>
        <div class="row q-col-gutter-xl">
          <div class="col-12 col-md">
            <div class="q-gutter-sm">
              <readonly-field :label="$t('place')" :value="internship.Place?.name || '-'" class="col-12 col-md" />
              <div class="row q-col-gutter-lg q-pt-sm q-pl-sm">
                <readonly-field
                  :label="$t('field.start_date')"
                  :value="internship.start_date || '-'"
                  class="col-12 col-md"
                />
                <readonly-field
                  :label="$t('field.end_date')"
                  :value="internship.end_date || '-'"
                  class="col-12 col-md"
                />
                <readonly-field
                  :label="$t('field.hour', 9)"
                  :value="internship._tags_dict?.['hours.total'] ?? '-'"
                  class="col-12 col-md"
                  :control-class="
                    internship._tags_dict?.['hours.approved'] != internship._tags_dict?.['hours.total']
                      ? 'bg-yellow-2 text-orange-8 text-weight-bold'
                      : ''
                  "
                />
              </div>
              <readonly-field
                :label="$t('period')"
                :value="internship.Period?.full_name || '-'"
                class="col-12 col-md"
              />
              <readonly-field
                :label="$t('discipline')"
                :value="internship.Discipline?.name || '-'"
                class="col-12 col-md"
              />
            </div>
          </div>
          <div v-if="hasCertificate" class="col-12 col-md">
            <div v-if="internship.id in certificateData" class="bg-grey-2 q-pa-md">
              <a
                v-if="certificateData[internship.id].is_approved"
                :href="certificateData[internship.id].url"
                target="_blank"
                class="float-right"
              >
                <q-icon :name="iconDownload" size="sm" />
              </a>
              <p><q-icon :name="iconCertificate" class="q-mr-sm" />{{ $t('certificate') }}</p>
              <div class="q-gutter-sm">
                <readonly-field
                  :label="$t('field.updated_at')"
                  :value="formatDate(certificateData[internship.id].updated_at)"
                  class="col-12 col-md"
                />
                <readonly-field
                  v-for="item in internship.Period?.configuration['certificate_items'] || []"
                  :key="item.code"
                  :label="item.title['nl']"
                  :value="certificateData[internship.id].data[item.code] || '-'"
                  class="col-12 col-md"
                />
              </div>
              <div v-if="!certificateData[internship.id].is_approved" class="text-right">
                <q-btn
                  @click="approveCertificateData(certificateData[internship.id])"
                  color="primary"
                  outline
                  :label="$t('form.certificate_data.approve')"
                  class="q-mt-md"
                />
              </div>
              <p v-else class="text-green q-mt-md q-mb-none text-weight-bold">
                <q-icon :name="iconCheck" class="q-mr-sm" />
                {{ $t('form.certificate_data.approved') }}
              </p>
            </div>
          </div>
        </div>
      </q-timeline-entry>
    </template>
  </q-timeline>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';
import { formatDate } from '@/utils/dates.js';
import { tags_to_dict } from '@/utils/tags.ts';

import { useStore } from '../../store.js';

import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import RemarksDialog from '@/components/rel/RemarksDialog.vue';

import {
  iconCertificate,
  iconChat,
  iconChatBadge,
  iconCheck,
  iconDownload,
  iconNotifyError,
  iconNotifyWarning,
} from '@/icons';

const emit = defineEmits(['delete:obj']);

const props = defineProps<{
  student: Student;
  currentInternshipId: number;
  hasCertificate: boolean;
}>();

const { t } = useI18n();
const store = useStore();

const { trackMap } = storeToRefs(store);

const internshipHistory = ref<Internship[]>([]);
const certificateData = ref<Record<number, Certificate>>({});

function approveCertificateData(certificate: Certificate) {
  confirm(t('form.certificate_data.confirm_approve'), () => {
    api.post(certificate.self + 'approve/').then(() => {
      notify.success(t('form.certificate_data.approved'));
      certificate.is_approved = true;
    });
  });
}

onMounted(async () => {
  try {
    const response = await api.get(props.student.self + 'internship_history/');
    internshipHistory.value = (response.data as Internship[]).map((obj) => ({
      ...obj,
      Track: obj.track ? trackMap.value.get(obj.track) : null,
      _tags_dict: tags_to_dict(obj.tags),
    }));

    if (props.hasCertificate) {
      const certificatePromises = internshipHistory.value.map(async (internship) => {
        try {
          const certResponse = await api.get(internship.rel_certificates);
          if (certResponse.data.length > 0) {
            certificateData.value[internship.id] = certResponse.data[0] as Certificate;
          }
        } catch (error) {
          console.error(`Error fetching certificate for internship ${internship.id}:`, error);
        }
      });

      await Promise.all(certificatePromises);
    }
  } catch (error) {
    notify.error(t('error.fetching_internship_history'));
  }
});
</script>
