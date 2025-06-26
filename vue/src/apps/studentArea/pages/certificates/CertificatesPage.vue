<template>
  <div class="row q-col-gutter-sm q-mb-lg">
    <h3 class="text-ugent col-12 col-md-3 q-mb-none">{{ $t('certificate_data') }}</h3>
    <div class="col"></div>
  </div>
  <div v-for="internship in inertiaInternshipHistory" :key="internship.id">
    <certificate-form :internship="internship" class="q-mb-sm" />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { usePage } from '@inertiajs/vue3';

import CertificateForm from '../../components/CertificateForm.vue';

const page = usePage();

const inertiaInternshipHistory = computed<Internship[]>(() => (page.props?.internship_history as Internship[]) || []);
</script>
