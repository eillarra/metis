<style lang="scss">
$in-table-dense-field-height: 28px;

.ugent__data-table {
  &.dense {
    .q-field--dense .q-field__control,
    .q-field--dense .q-field__marginal {
      height: $in-table-dense-field-height;
    }
    .q-field--auto-height.q-field--dense .q-field__control,
    .q-field--auto-height.q-field--dense .q-field__native {
      min-height: $in-table-dense-field-height;
    }
  }

  // Only show pointer cursor if the row is clickable
  .q-table tbody tr {
    cursor: default;
    &.cursor-pointer {
      cursor: pointer;
    }
  }

  &.no-row-click {
    .q-table tbody tr {
      cursor: default !important;
    }
  }

  .q-table {
    max-width: 100%;

    th,
    td {
      background-color: white;
      max-width: 300px;
      overflow: hidden;
      white-space: nowrap;
      text-overflow: ellipsis;
    }

    th.sticky-left,
    td.sticky-left {
      position: -webkit-sticky;
      position: sticky;
      left: 0;
      z-index: 1;
    }

    th.sticky-right,
    td.sticky-right {
      position: -webkit-sticky;
      position: sticky;
      right: 0;
      z-index: 2;
    }
  }

  .q-field,
  thead th,
  tbody td {
    font-size: 1em;
  }

  thead th {
    font-family: 'UGent Panno Medium', 'Arial', sans-serif;
  }

  .q-table__bottom {
    font-size: smaller;
  }
}
</style>

<template>
  <div>
    <div v-if="!hideToolbar" class="row q-col-gutter-sm q-mb-lg">
      <q-input v-if="queryColumns" v-model="query" clearable dense square filled type="text" class="col-12 col-md">
        <template #prepend>
          <q-icon :name="iconSearch" />
        </template>
      </q-input>
      <q-space v-else />
      <q-select
        v-if="!hideColumnSelector"
        v-model="visibleColumns"
        multiple
        dense
        square
        filled
        options-dense
        :display-value="$q.lang.table.columns"
        :options="selectableColumns"
        option-disable="required"
        option-value="name"
        option-label="label"
        class="col col-md-2"
        emit-value
        map-options
      >
        <template #prepend>
          <q-icon :name="iconColumns" :size="iconSizeToolbar" />
        </template>
      </q-select>
      <div v-if="createFormComponent" class="col-auto ugent__create-btn row no-wrap items-center q-gutter-x-xs">
        <q-btn
          unelevated
          color="blue-1"
          :label="$t('form.new')"
          :icon="iconAdd"
          class="text-ugent"
          @click="createDialogVisible = true"
        />
        <q-btn
          v-if="bulkComponent"
          unelevated
          color="blue-1"
          :icon="props.bulkIcon || iconGroupAdd"
          class="text-ugent"
          @click="bulkDialogVisible = true"
        >
          <q-tooltip :delay="250">{{ bulkTooltip || $t('form.student.bulk.bulk_import') }}</q-tooltip>
        </q-btn>
      </div>
      <slot name="selected-action" v-if="selected"></slot>
    </div>
    <q-table
      class="ugent__data-table q-mb-xl"
      :class="{ 'no-row-click': !isRowClickable }"
      flat
      dense
      :rows="queriedRows"
      :columns="extendedColumns"
      :visible-columns="activeColumns.concat(['edit', 'remove'])"
      :row-key="(row) => row._self.id ?? `place-${row._self.place?.id}`"
      :loading="loading && queriedRows.length === 0"
      :hide-pagination="hidePagination"
      :pagination="initialPagination"
      binary-state-sort
      :selection="selection || 'none'"
      v-model:selected="selected"
      @row-click="(evt, row) => isRowClickable && onRowClick(evt, row)"
    >
      <template #loading>
        <div class="flex items-center text-body2 q-pl-md">
          <q-spinner color="grey-6" size="32px" />
          <span class="q-ml-sm text-grey-6">{{ $t('loading') }}</span>
        </div>
      </template>
      <template #no-data>
        <no-results v-if="!loading" />
      </template>
      <template #header-selection="scope">
        <q-checkbox
          v-model="scope.selected"
          :disable="!selectableAmount"
          size="sm"
          dense
          :color="selectableAmount ? 'grey-8' : 'grey-4'"
          keep-color
        />
      </template>
      <template #body-selection="scope">
        <q-checkbox
          v-model="scope.selected"
          :disable="scope.row._hide_selection"
          size="sm"
          dense
          :color="!scope.row._hide_selection ? 'grey-8' : 'grey-4'"
          keep-color
        />
      </template>
      <template #body-cell="props">
        <!-- Custom boolean field -->
        <q-td
          :props="props"
          :auto-width="
            props.col.name.startsWith('is_') ||
            props.col.name.startsWith('has_') ||
            props.col.name == 'last_login' ||
            props.col.autoWidth
          "
          :class="(props.row._class || '') + (isRowClickable ? ' cursor-pointer' : '')"
        >
          <span v-if="props.col.name.startsWith('is_') || props.col.name.startsWith('has_')">
            <slot :name="`body-cell-${props.col.name}`" :row="props.row" :value="props.value">
              <q-icon v-if="props.value" :name="iconTableBoolTrue" color="green" :size="iconSize" />
              <q-icon v-else :name="iconTableBoolFalse" color="grey" :size="iconSize" />
            </slot>
          </span>
          <span v-else-if="props.col.name.endsWith('_badge')" class="q-gutter-x-xs">
            <q-badge v-if="props.value" outline :label="props.value" color="dark" />
          </span>
          <span v-else-if="props.col.name == 'certificate'">
            <q-icon v-if="props.value == 'approved'" :name="iconTableBoolTrue" color="green" :size="iconSize" />
            <q-icon
              v-else-if="props.value == 'pending'"
              :name="iconTableCheckPending"
              color="orange-8"
              :size="iconSize"
            />
            <q-icon v-else :name="iconTableBoolFalse" color="grey" :size="iconSize" />
          </span>
          <span v-else-if="props.col.name == 'remarks'">
            <remarks-dialog
              :api-endpoint="props.row._remarks_endpoint"
              :title="props.row._remarks_title || undefined"
              :visibilityOptions="props.row._remarks_visibility_options || undefined"
              :icon="props.value > 0 ? iconChatBadge : iconChat"
              :icon-color="props.value > 0 ? 'dark' : 'grey-4'"
            />
          </span>
          <span v-else-if="props.col.name == 'files'">
            <q-icon v-if="props.row._files_icon" :name="props.row._files_icon" color="black" :size="iconSize">
              <q-tooltip v-if="props.row._files_icon_tooltip" :delay="250">{{
                props.row._files_icon_tooltip
              }}</q-tooltip>
            </q-icon>
            <files-dialog
              v-else
              :api-endpoint="props.row._files_endpoint"
              :title="props.row._files_title || undefined"
              :type-options="props.row._files_type_options || undefined"
              :visibility-options="props.row._files_visibility_options || undefined"
              :icon="props.value === 'complete' ? iconFilesBadge : iconFilesEmpty"
              :icon-color="props.value === 'complete' ? 'dark' : props.value === 'partial' ? 'orange-8' : 'grey-4'"
            />
          </span>
          <span v-else-if="props.col.name.startsWith('steps_')" class="q-gutter-x-xs">
            <q-icon v-for="(step, k) in props.value" :key="k" :name="step.icon" :color="step.color" :size="iconSize" />
          </span>
          <span v-else-if="props.col.name == 'disciplines'" class="q-gutter-x-xs">
            <q-badge outline v-for="d in props.value" :key="d.code" :label="d.name" color="dark" />
          </span>
          <span v-else-if="props.col.name.startsWith('check_')" class="q-gutter-x-xs">
            <span>{{ props.value[0] }}</span>
            <q-icon
              :name="props.value[1] == true ? iconTableCheck : iconTableCheckPending"
              :color="props.value[1] == true ? 'dark' : 'orange-8'"
              :size="iconSize"
              class="q-ml-xs"
            />
          </span>
          <div v-else-if="props.col.name.startsWith('progress_')" class="row full-width items-center">
            <div class="col-9 q-pr-xs">
              <q-linear-progress
                rounded
                :value="props.value / 100"
                :color="props.value < 100 ? 'primary' : 'green'"
                :instant-feedback="false"
              />
            </div>
            <div class="col text-right text-caption">{{ props.value }}%</div>
          </div>
          <span v-else>{{ props.value }}</span>
        </q-td>
      </template>
      <template #body-cell-email="props">
        <!-- Custom email field -->
        <q-td :props="props" auto-width :class="props.row._class || ''">
          {{ props.row.email }}
          <q-icon
            @click.stop="copyText(props.row.email)"
            :name="iconCopy"
            :size="iconSize"
            class="cursor-pointer q-ml-xs"
          />
        </q-td>
      </template>
      <template #body-cell-actions="props">
        <!-- Actions -->
        <q-td :props="props" auto-width :class="props.row._class || ''">
          <slot name="actions" :row="props.row"></slot>
        </q-td>
      </template>
      <template #body-cell-remove="props">
        <!-- Remove icon -->
        <q-td :props="props" auto-width :class="props.row._class || ''">
          <q-icon
            @click.stop="removeRow(props.row)"
            :name="iconDelete"
            :size="iconSize"
            color="red"
            class="cursor-pointer"
          />
        </q-td>
      </template>
      <template #body-cell-edit="props">
        <!-- Edit icon -->
        <q-td :props="props" auto-width :class="props.row._class || ''">
          <q-icon
            @click="selectObj(props.row)"
            :name="openDialog ? iconOpenDialog : iconEdit"
            :size="iconSize"
            color="ugent"
            class="cursor-pointer"
          />
        </q-td>
      </template>
      <template #body-cell-download="props">
        <!-- Download icon -->
        <q-td :props="props" auto-width :class="props.row._class || ''">
          <a :href="props.row.download" target="_blank" rel="noopener" class="inherit">
            <q-icon :name="iconDownload" :size="iconSize" color="ugent" class="cursor-pointer" />
          </a>
        </q-td>
      </template>
    </q-table>
    <q-dialog v-if="formComponent" v-model="dialogVisible" :position="openDialog ? 'bottom' : 'standard'">
      <component
        :is="selectedFormComponent || formComponent"
        v-bind="formProps"
        :obj="selectedObj"
        @delete:obj="() => (selectedObj = null)"
        @saved="handleSaved"
        @resent="handleResent"
        @edit:row="selectObj"
      />
    </q-dialog>
    <q-dialog v-if="createFormComponent" v-model="createDialogVisible" position="standard">
      <component
        :is="createFormComponent"
        v-bind="createFormProps"
        @create:obj="handleCreateObj"
        @saved="handleSaved"
        :parent="createParent"
      />
    </q-dialog>
    <q-dialog v-if="bulkComponent" v-model="bulkDialogVisible" position="standard">
      <component :is="bulkComponent" @create:obj="handleBulkCreateObj" :parent="createParent" />
    </q-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch, ComponentOptions, getCurrentInstance } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { useI18n } from 'vue-i18n';
import { copyToClipboard } from 'quasar';
import { cloneDeep } from 'lodash-es';
import { Md5 } from 'ts-md5';

import { notify } from '@/notify';
import { storage } from '@/storage';
import { normalizeForSearch } from '@/utils/text';

import NoResults from '@/components/NoResults.vue';
import FilesDialog from '@/components/rel/FilesDialog.vue';
import RemarksDialog from '@/components/rel/RemarksDialog.vue';

import {
  iconAdd,
  iconChat,
  iconChatBadge,
  iconColumns,
  iconFiles,
  iconFilesBadge,
  iconFilesEmpty,
  iconCopy,
  iconDelete,
  iconDownload,
  iconEdit,
  iconGroupAdd,
  iconOpenDialog,
  iconSearch,
  iconTableBoolTrue,
  iconTableBoolFalse,
  iconTableCheck,
  iconTableCheckPending,
} from '@/icons';

const emit = defineEmits(['update:selected', 'remove:row', 'saved', 'row-click', 'resent']);

const router = useRouter();
const route = useRoute();
const { t } = useI18n();

const props = defineProps<{
  columns: object[];
  rows: QuasarTableRow[];
  rowsPerPage?: number;
  queryColumns?: string[];
  hiddenColumns?: string[];
  formComponent?: ComponentOptions | undefined;
  createFormComponent?: ComponentOptions | undefined;
  formProps?: Record<string, unknown>;
  createFormProps?: Record<string, unknown>;
  bulkComponent?: ComponentOptions | undefined;
  bulkIcon?: string | undefined;
  bulkTooltip?: string | undefined;
  createParent?: object;
  sortBy?: string;
  loading?: boolean;
  hideToolbar?: boolean;
  hideColumnSelector?: boolean;
  hidePagination?: boolean;
  inDialog?: boolean;
  selection?: 'multiple' | 'single' | 'none';
  selected?: QuasarTableRow[];
  openDialog?: boolean /* TODO: this can be solved in another way, as it is only for custom open icon */;
  removable?: boolean;
  rowClickable?: boolean;
}>();

const openDialog = ref<boolean>(props.openDialog || false);
const selected = ref<QuasarTableRow[]>(props.selected || []);
const selectableAmount = computed<number>(() => props.rows.filter((r) => !r._hide_selection).length);

const initialPagination = {
  rowsPerPage: props.rowsPerPage || 25,
  sortBy: props.sortBy?.replace('-', '') || undefined,
  descending: props.sortBy?.startsWith('-') || false,
};

const iconSizeToolbar = '18px';
const iconSize = '16px';

const extendedColumns = computed(() => {
  const columns: any[] = [...props.columns];

  // add custom edit field
  if (props.formComponent) {
    columns.push({
      name: 'edit',
      label: '',
      field: 'edit',
      align: 'center',
      headerClasses: 'sticky-right',
      classes: 'sticky-right',
    });
  }

  // add custom remove field
  if (props.removable) {
    columns.push({
      name: 'remove',
      label: '',
      field: 'remove',
      align: 'center',
      headerClasses: 'sticky-right',
      classes: 'sticky-right',
    });
  }

  return columns;
});

const selectableColumns = computed(() => props.columns.filter((c: any) => c.label));

const parentName = (getCurrentInstance()?.parent?.type.__name || '') + (props.inDialog ? '-dialog' : '');
const fullPath = `${window.location.href.split('#')[0]}#${route.path}&component=${parentName}`;
const queryStorageKey = Md5.hashStr(`data_table.query.${fullPath}`);
const query = ref<string>(
  props.hideToolbar || props.inDialog ? '' : storage.get(queryStorageKey) || route.query.q?.toString() || '',
);
const queriedRows = computed(() => {
  if (!query.value || !props.queryColumns) {
    return props.rows;
  }

  // we split the query search and count the matches
  // if the number of matches is equal to the number of query terms, we have a match

  const queryTerms = query.value
    .split(' ')
    .map((term) => normalizeForSearch(term))
    .filter((term) => term.length > 0);

  return props.rows.filter((row) => {
    let matches = 0;

    for (const queryTerm of queryTerms) {
      for (const column of props.queryColumns as string[]) {
        const columnValue = row[column];
        if (columnValue && typeof columnValue === 'string' && normalizeForSearch(columnValue).includes(queryTerm)) {
          matches++;
          break;
        }
      }
    }
    return matches === queryTerms.length;
  });
});

const visibleColumnsStorageKey = Md5.hashStr(`data_table.visible_columns.${fullPath}`);
const visibleColumns = ref<string[]>(props.hideToolbar ? [] : storage.get(visibleColumnsStorageKey) || []);
const activeColumns = computed<string[]>(() => {
  if (props.hideColumnSelector) {
    return props.columns.map((c: any) => c.name);
  }
  // Ensure "actions" column is always visible if it exists in definition, since it is structural
  const actionsCol = props.columns.find((c: any) => c.name === 'actions');
  if (actionsCol && !visibleColumns.value.includes('actions')) {
    return [...visibleColumns.value, 'actions'];
  }
  return visibleColumns.value;
});

const createDialogVisible = ref<boolean>(false);
const bulkDialogVisible = ref<boolean>(false);
const selectedObj = ref<object | null>(null);
// Rows may override the dialog's form component (e.g. umbrella rows open their own dialog).
const selectedFormComponent = ref<ComponentOptions | undefined>(undefined);
const dialogVisible = computed<boolean>({
  get() {
    return !!selectedObj.value;
  },
  set(value) {
    if (!value) {
      selectedObj.value = null;
    }
  },
});

const isRowClickable = computed(() => {
  if (props.rowClickable) return true;
  // Checking for formComponent existence might not be enough if it is passed but null/undefined,
  // but prop type says ComponentOptions | undefined.
  // We use !! to coerce to boolean.
  return !!props.formComponent;
});

function copyText(text: string) {
  copyToClipboard(text).then(() => {
    notify.info(t('copied_to_clipboard'));
  });
}

function removeRow(row: object) {
  emit('remove:row', row);
}

function handleCreateObj() {
  createDialogVisible.value = false;
}

function handleBulkCreateObj() {
  bulkDialogVisible.value = false;
}

function handleSaved(...args: any[]) {
  emit('saved', ...args);
  // Close both types of dialogs after successful save
  createDialogVisible.value = false;
  selectedObj.value = null; // This will close the regular dialog via the computed dialogVisible
}

function handleResent(...args: any[]) {
  emit('resent', ...args);
  // Close the dialog after a successful resend
  selectedObj.value = null;
}

function selectObj(row: { _self: object; _form_component?: ComponentOptions }) {
  selectedObj.value = cloneDeep(row._self);
  selectedFormComponent.value = row._form_component || props.formComponent;
}

function onRowClick(_evt: Event, row: { _self: object }) {
  // If explicitly clickable via prop or if there is a form component to open
  if (props.rowClickable) {
    emit('row-click', row);
  }

  // If there is a form component, we also select the object to open the dialog
  if (props.formComponent) {
    selectObj(row);
  }
}

onMounted(() => {
  if (visibleColumns.value.length === 0) {
    visibleColumns.value = props.columns
      .filter((c: any) => !props.hiddenColumns?.includes(c.name))
      .map((c: any) => c.name);
  }
});

watch(query, (newVal) => {
  if (props.inDialog) return;
  router.push({ query: { q: newVal || undefined } });
  storage.set(queryStorageKey, newVal);
});

watch(visibleColumns, (newVal) => {
  storage.set(visibleColumnsStorageKey, newVal);
});

if (!props.hideToolbar && storage.get(queryStorageKey)) {
  router.push({ query: { q: storage.get(queryStorageKey) } });
}

watch(selected, (val) => {
  if (!val) return;
  if (val.length !== props.selected?.length) {
    emit('update:selected', val);
  }
});

// watch if props.selected is emptied or filled

watch(
  () => props.selected,
  (val) => {
    if (!val || (val.length === 0 && selected.value.length > 0)) {
      selected.value = [];
    } else {
      selected.value = val.filter((obj) => !obj._hide_selection);
    }
  },
);
</script>
