<template>
  <div v-if="loading" class="flex flex-center q-mt-xl">
    <q-spinner color="grey-3" size="4em" />
  </div>
  <div v-else>
    <div v-show="pendingTexts.length" class="q-gutter-sm q-mb-md">
      <q-banner
        v-for="textType in pendingTexts"
        :key="textType.code"
        inline-actions
        class="bg-blue-1 cursor-pointer"
        @click="addText(textType)"
      >
        <template #default>
          <span class="text-body1"
            ><q-icon :name="iconAdd" class="q-mr-sm" />{{
              locale === 'en' ? textType.title.en : textType.title.nl
            }}</span
          >
        </template>
        <template #action>
          <q-btn unelevated flat color="ugent" :label="$t('form.add')" no-caps></q-btn>
        </template>
      </q-banner>
    </div>
    <div class="row q-col-gutter-sm q-mt-none">
      <div
        v-for="textEntry in texts"
        :key="textEntry.id"
        flat
        bordered
        class="col-4 col-md-2 align-items-stretch"
        :class="{ 'col-md-4': container }"
      >
        <q-card flat bordered class="column full-height">
          <q-card-section>
            <div v-if="locale == 'en'" class="text-h6">{{ textEntry.title_en }}</div>
            <div v-else class="text-h6">{{ textEntry.title_nl }}</div>
            <q-skeleton type="text" animation="none" class="q-mt-md" />
            <q-skeleton type="text" animation="none" width="60%" />
          </q-card-section>
          <q-space />
          <q-card-actions class="use-default-q-btn">
            <q-space />
            <q-btn
              square
              unelevated
              :icon="iconEdit"
              @click="obj = textEntry as TextEntry"
              color="ugent"
              no-caps
              size="sm"
              class="q-mb-sm q-mr-sm"
            />
          </q-card-actions>
        </q-card>
      </div>
    </div>
  </div>
  <q-dialog v-model="dialogVisible" position="bottom">
    <text-entry-form
      v-if="obj"
      :model-value="obj"
      :api-endpoint="apiEndpoint"
      :text-type="selectedTextType"
      @saved="onSaved"
      @deleted="onDeleted"
    />
  </q-dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';

import TextEntryForm from './TextEntryForm.vue';

import { iconAdd, iconEdit } from '@/icons';

const { locale } = useI18n();

const props = defineProps<{
  apiEndpoint: ApiEndpoint | null;
  textTypes: TextEntryType[];
  container?: boolean;
}>();

const obj = ref<TextEntry | null>(null);
const loading = ref<boolean>(true);
const texts = ref<TextEntry[]>([]);

const selectedTextType = computed<TextEntryType | null>(() => {
  if (!obj.value) return null;
  return props.textTypes.find((c) => c.code === (obj.value as TextEntry).code) || null;
});

const dialogVisible = computed<boolean>({
  get() {
    return !!obj.value;
  },
  set(value) {
    if (!value) {
      obj.value = null;
    }
  },
});

const pendingTexts = computed<TextEntryType[]>(() => {
  if (!texts.value || !props.textTypes?.length) return [];
  // check what content types are not yet in the texts, via code
  return props.textTypes.filter((c) => !texts.value.find((d) => d.code === c.code));
});

async function fetchTexts() {
  if (!props.apiEndpoint) return;
  await api.get<TextEntry[]>(props.apiEndpoint).then((res) => {
    texts.value = res.data.sort((a, b) => a.code.localeCompare(b.code));
    loading.value = false;
  });
}

async function addText(textType: TextEntryType) {
  obj.value = <TextEntry>{
    code: textType.code,
    title_en: textType.title['en'],
    title_nl: textType.title['nl'],
    text_en: '',
    text_nl: '',
  };
}

function onSaved(data: TextEntry) {
  const idx = texts.value.findIndex((c) => c.id === data.id);
  if (idx >= 0) {
    texts.value.splice(idx, 1, data);
  } else {
    texts.value.push(data);
  }
  obj.value = null;
}

function onDeleted(deletedObj: TextEntry) {
  const idx = texts.value.findIndex((c) => c.id === deletedObj.id);
  if (idx >= 0) {
    texts.value.splice(idx, 1);
  }
  obj.value = null;
}

fetchTexts();

watch(() => props.apiEndpoint, fetchTexts);
</script>
