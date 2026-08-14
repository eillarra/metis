<template>
  <q-expansion-item
    v-model="expanded"
    dense
    :icon="iconDataObject"
    :label="$t('cheat_sheet.title')"
    :caption="$t('cheat_sheet.hint')"
    header-class="cheat-sheet__header"
  >
    <div class="q-pa-sm">
      <div v-if="generalTags.length" class="q-mb-sm">
        <div class="text-subtitle2 text-weight-medium q-mb-xs">{{ $t('cheat_sheet.general_tags') }}</div>
        <div
          v-for="item in generalTags"
          :key="item.tag"
          class="cheat-sheet__row cursor-pointer q-pa-xs rounded-borders"
          @click="copyTag(item.tag)"
        >
          <code class="cheat-sheet__tag">{{ item.tag }}</code>
          <span class="text-caption text-grey-7 q-ml-sm">{{ item.description }}</span>
        </div>
      </div>

      <div v-if="projectFileTags.length" class="q-mb-sm">
        <div class="text-subtitle2 text-weight-medium q-mb-xs">{{ $t('cheat_sheet.project_file_types') }}</div>
        <div
          v-for="item in projectFileTags"
          :key="item.tag"
          class="cheat-sheet__row cursor-pointer q-pa-xs rounded-borders"
          @click="copyTag(item.tag)"
        >
          <code class="cheat-sheet__tag">{{ item.tag }}</code>
          <span class="text-caption text-grey-7 q-ml-sm">{{ item.description }}</span>
        </div>
      </div>

      <div v-if="placesFileTags.length" class="q-mb-sm">
        <div class="text-subtitle2 text-weight-medium q-mb-xs">{{ $t('cheat_sheet.places_file_types') }}</div>
        <div
          v-for="item in placesFileTags"
          :key="item.tag"
          class="cheat-sheet__row cursor-pointer q-pa-xs rounded-borders"
          @click="copyTag(item.tag)"
        >
          <code class="cheat-sheet__tag">{{ item.tag }}</code>
          <span class="text-caption text-grey-7 q-ml-sm">{{ item.description }}</span>
        </div>
      </div>

      <div v-if="documentTypeTags.length" class="q-mb-sm">
        <div class="text-subtitle2 text-weight-medium q-mb-xs">{{ $t('cheat_sheet.document_types') }}</div>
        <div
          v-for="item in documentTypeTags"
          :key="item.tag"
          class="cheat-sheet__row cursor-pointer q-pa-xs rounded-borders"
          @click="copyTag(item.tag)"
        >
          <code class="cheat-sheet__tag">{{ item.tag }}</code>
          <span class="text-caption text-grey-7 q-ml-sm">{{ item.description }}</span>
        </div>
      </div>

      <div v-if="generatedDocumentTags.length" class="q-mb-sm">
        <div class="text-subtitle2 text-weight-medium q-mb-xs">{{ $t('cheat_sheet.generated_document_types') }}</div>
        <div
          v-for="item in generatedDocumentTags"
          :key="item.tag"
          class="cheat-sheet__row cursor-pointer q-pa-xs rounded-borders"
          @click="copyTag(item.tag)"
        >
          <code class="cheat-sheet__tag">{{ item.tag }}</code>
          <span class="text-caption text-grey-7 q-ml-sm">{{ item.description }}</span>
        </div>
      </div>
    </div>
  </q-expansion-item>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { copyToClipboard } from 'quasar';

import { notify } from '@/notify';
import { iconDataObject } from '@/icons';

const { locale, t } = useI18n();

const props = defineProps<{
  project?: Project | undefined;
  contextSchema?: EmailContextSchema | undefined;
}>();

const expanded = ref(false);

interface CheatSheetTag {
  tag: string;
  /** Top-level context key (e.g. "user", "internship") used for schema filtering. */
  key: string;
  description: string;
}

const ALL_GENERAL_TAGS: CheatSheetTag[] = [
  // Education
  { tag: '{{ education.short_name }}', key: 'education', description: t('cheat_sheet.tag.education.short_name') },
  { tag: '{{ education.code }}', key: 'education', description: t('cheat_sheet.tag.education.code') },
  { tag: '{{ education.office_email }}', key: 'education', description: t('cheat_sheet.tag.education.office_email') },
  // Project
  { tag: '{{ project.name }}', key: 'project', description: t('cheat_sheet.tag.project.name') },
  { tag: '{{ project.full_name }}', key: 'project', description: t('cheat_sheet.tag.project.full_name') },
  // Internship
  { tag: '{{ internship.start_date }}', key: 'internship', description: t('cheat_sheet.tag.internship.start_date') },
  { tag: '{{ internship.end_date }}', key: 'internship', description: t('cheat_sheet.tag.internship.end_date') },
  { tag: '{{ internship.block_name }}', key: 'internship', description: t('cheat_sheet.tag.internship.block_name') },
  {
    tag: '{{ internship.duration_weeks }}',
    key: 'internship',
    description: t('cheat_sheet.tag.internship.duration_weeks'),
  },
  {
    tag: '{{ internship.period.full_name }}',
    key: 'internship',
    description: t('cheat_sheet.tag.internship.period_full_name'),
  },
  // Place
  { tag: '{{ place.name }}', key: 'place', description: t('cheat_sheet.tag.place.name') },
  { tag: '{{ place.get_office_url }}', key: 'place', description: t('cheat_sheet.tag.place.get_office_url') },
  // Student / Contact (recipient)
  { tag: '{{ student.name }}', key: 'student', description: t('cheat_sheet.tag.student.name') },
  { tag: '{{ student.user.email }}', key: 'student', description: t('cheat_sheet.tag.student.user_email') },
  { tag: '{{ user.first_name }}', key: 'user', description: t('cheat_sheet.tag.user.first_name') },
  { tag: '{{ user.name }}', key: 'user', description: t('cheat_sheet.tag.user.name') },
  { tag: '{{ user.email }}', key: 'user', description: t('cheat_sheet.tag.user.email') },
  // Evaluation
  { tag: '{{ evaluation.name }}', key: 'evaluation', description: t('cheat_sheet.tag.evaluation.name') },
  {
    tag: '{{ evaluation_period.number }}',
    key: 'evaluation_period',
    description: t('cheat_sheet.tag.evaluation_period.number'),
  },
  // Questioning
  { tag: '{{ questioning.end_at }}', key: 'questioning', description: t('cheat_sheet.tag.questioning.end_at') },
  {
    tag: '{{ questioning.period.full_name }}',
    key: 'questioning',
    description: t('cheat_sheet.tag.questioning.period_full_name'),
  },
  {
    tag: '{{ questioning.get_places_pdf }}',
    key: 'questioning',
    description: t('cheat_sheet.tag.questioning.get_places_pdf'),
  },
  // URLs
  { tag: '{{ form_url }}', key: 'form_url', description: t('cheat_sheet.tag.form_url') },
  { tag: '{{ base_url }}', key: 'base_url', description: t('cheat_sheet.tag.base_url') },
  {
    tag: '{{ confirm_uptodate_url }}',
    key: 'confirm_uptodate_url',
    description: t('cheat_sheet.tag.confirm_uptodate_url'),
  },
];

const generalTags = computed<CheatSheetTag[]>(() => {
  const available = props.contextSchema?.available_keys;
  if (!available) return ALL_GENERAL_TAGS;
  return ALL_GENERAL_TAGS.filter((tag) => available.includes(tag.key));
});

/** Whether the project key is available (drives the project file-types section). */
const projectAvailable = computed(() => {
  const available = props.contextSchema?.available_keys;
  if (!available) return true;
  return available.includes('project');
});

/** Whether the internship key is available (drives internship file-types / document-types). */
const internshipAvailable = computed(() => {
  const available = props.contextSchema?.available_keys;
  if (!available) return true;
  return available.includes('internship');
});

const projectFileTags = computed<CheatSheetTag[]>(() => {
  if (!projectAvailable.value) return [];
  const fileTypes = props.project?.configuration?.file_types || [];

  return fileTypes.map((fileType) => ({
    tag: `{{ project.get_shared_url_${fileType.code} }}`,
    key: 'project',
    description: fileType.title[locale.value as 'en' | 'nl'] || fileType.title.en,
  }));
});

const placesFileTags = computed<CheatSheetTag[]>(() => {
  if (!internshipAvailable.value) return [];
  const fileTypes = props.project?.configuration?.places?.file_types || [];

  return fileTypes.map((fileType) => ({
    tag: `{{ internship.get_shared_url_${fileType.code} }}`,
    key: 'internship',
    description: fileType.title[locale.value as 'en' | 'nl'] || fileType.title.en,
  }));
});

const documentTypeTags = computed<CheatSheetTag[]>(() => {
  if (!internshipAvailable.value) return [];
  const documentTypes = props.project?.document_types || [];

  return documentTypes.map((documentType) => ({
    tag: `{{ internship.get_shared_document_url_${documentType.code} }}`,
    key: 'internship',
    description: documentType.name,
  }));
});

const generatedDocumentTags = computed<CheatSheetTag[]>(() => {
  if (!internshipAvailable.value) return [];
  const generatedTypes = props.project?.configuration?.generated_document_types || [];

  return generatedTypes.map((docType) => ({
    tag: `{{ internship.get_shared_document_url_${docType.code} }}`,
    key: 'internship',
    description: docType.title[locale.value as 'en' | 'nl'] || docType.title.en,
  }));
});

async function copyTag(tag: string) {
  try {
    await copyToClipboard(tag);
    notify.info(t('copied_to_clipboard'));
  } catch (error) {
    console.error('Error copying tag:', error);
    notify.error(t('shared_files.copy_failed'));
  }
}
</script>

<style scoped>
.cheat-sheet__header :deep(.q-separator) {
  display: none;
}

.cheat-sheet__row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.cheat-sheet__row:hover {
  background: rgba(0, 0, 0, 0.04);
}

.cheat-sheet__tag {
  white-space: nowrap;
  font-size: 0.8rem;
}
</style>
