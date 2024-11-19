<template>
  <q-item clickable class="q-py-md" :class="completed ? 'bg-grey-1' : 'bg-yellow-1'">
    <q-item-section avatar>
      <q-avatar>
        <slot name="icon">
          <q-icon v-if="icon" :name="icon" size="sm" />
        </slot>
      </q-avatar>
    </q-item-section>
    <q-item-section>
      <q-item-label lines="1">
        <q-item-section>
          <q-item-label class="text-weight-bold">{{ title }}</q-item-label>
          <q-item-label v-if="cta" class="text-grey-8">{{ cta }}</q-item-label>
          <q-item-label v-if="deadline" caption class="text-ugent"
            >Deadline: <strong>{{ formattedDeadline }}</strong></q-item-label
          >
        </q-item-section>
      </q-item-label>
    </q-item-section>
    <q-item-section side>
      <q-icon :name="iconEdit" />
    </q-item-section>
    <slot></slot>
  </q-item>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { formatDate } from '@/utils/dates';

import { iconEdit } from '@/icons';

const props = defineProps<{
  title: string;
  cta?: string;
  icon?: string;
  deadline?: string;
  completed?: boolean;
}>();

const formattedDeadline = computed<string>(() =>
  props.deadline ? formatDate(props.deadline, 'dddd, YYYY-MM-DD HH:mm') : '',
);
</script>
