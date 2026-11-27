<template>
  <q-scroll-area class="fit">
    <div class="q-pb-xl q-pr-md">
      <q-list :dense="$q.screen.gt.sm" class="q-mt-xs">
        <q-item-label header>{{ $t('internship', 9) }}</q-item-label>
        <q-item clickable :to="{ name: 'tasks' }" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconTasks" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('my_tasks') }}</q-item-section>
        </q-item>
        <!-- Disabled while the signature state loads and while texts are unsigned;
             open again after a failed request so an API hiccup cannot lock students out. -->
        <q-item
          :disable="initializing || allSigned === false"
          clickable
          :to="{ name: 'planning' }"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconCalendar" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('planning') }}</q-item-section>
        </q-item>
        <q-item
          :disable="initializing || allSigned === false"
          clickable
          :to="{ name: 'documents' }"
          active-class="bg-ugent text-white"
        >
          <q-item-section avatar>
            <q-icon :name="iconFiles" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('document', 9) }}</q-item-section>
        </q-item>
        <template v-if="showCertificate">
          <q-item-label header>{{ $t('certificate', 9) }}</q-item-label>
          <q-item clickable :to="{ name: 'certificates' }" active-class="bg-ugent text-white">
            <q-item-section avatar>
              <q-icon :name="iconCertificate" size="xs"></q-icon>
            </q-item-section>
            <q-item-section>{{ $t('certificate_data') }}</q-item-section>
          </q-item>
        </template>
        <q-item-label header>{{ $t('user_menu.account') }}</q-item-label>
        <!--<q-item clickable :to="{ name: 'contact_details' }" active-class="bg-ugent text-white">-->
        <q-item disable>
          <q-item-section avatar>
            <q-icon :name="iconAccount" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('user_menu.contact_details') }}</q-item-section>
        </q-item>
        <q-item v-if="showInfoSheet" clickable :to="{ name: 'infoSheet' }" active-class="bg-ugent text-white">
          <q-item-section avatar>
            <q-icon :name="iconInfoSheet" size="xs"></q-icon>
          </q-item-section>
          <q-item-section>{{ $t('info_sheet') }}</q-item-section>
        </q-item>
      </q-list>
    </div>
  </q-scroll-area>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';

import { useStore } from './store';

import { iconAccount, iconCalendar, iconCertificate, iconFiles, iconInfoSheet, iconTasks } from '@/icons';

const { education, allSigned, initializing } = storeToRefs(useStore());

const showInfoSheet = computed<boolean>(() => Boolean(education.value?.configuration.students.form));
const showCertificate = computed<boolean>(() => Boolean(education.value?.configuration.has_certificate));
</script>
