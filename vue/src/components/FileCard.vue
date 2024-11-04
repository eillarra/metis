<template>
  <q-card bordered class="use-default-q-btn">
    <q-card-section class="full-width">
      <div class="text-body1 ellipsis-3-lines">{{ title }}</div>
    </q-card-section>
    <q-space />
    <q-card-section class="q-pt-none">
      <div v-if="$slots.badges" class="q-gutter-x-xs q-mb-sm">
        <slot name="badges" />
        <q-badge v-if="fileType == 'pdf'" outline :ripple="false" dense color="red" label="PDF" class="text-caption" />
        <q-badge
          v-else-if="fileType == 'docx'"
          outline
          :ripple="false"
          dense
          color="blue"
          label="Word"
          class="text-caption"
        />
        <q-badge
          v-else-if="['xlsx', 'xls'].includes(fileType)"
          outline
          :ripple="false"
          dense
          color="green"
          label="Excel"
          class="text-caption"
        />
      </div>
      <q-skeleton type="text" animation="none" />
      <q-skeleton type="text" animation="none" width="60%" />
    </q-card-section>
    <q-separator />
    <q-card-actions class="use-default-q-btn">
      <slot name="actions" />
    </q-card-actions>
  </q-card>
</template>

<script setup lang="ts">
defineProps<{
  title: string;
  fileType?: string | undefined;
}>();
</script>
