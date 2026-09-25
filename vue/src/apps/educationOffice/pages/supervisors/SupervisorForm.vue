<template>
  <dialog-form :icon="iconSupervisor" :title="obj.user.name">
    <template #tabs>
      <q-tabs v-model="tab" dense shrink inline-label no-caps>
        <q-tab name="info" label="Info" :icon="iconInfo" />
        <q-tab name="remarks" :label="$t('remark', 9)" :icon="iconChat" />
      </q-tabs>
      <q-space />
      <q-tabs v-model="tab" dense shrink inline-label no-caps>
        <q-tab name="updated_by" :icon="iconTimeDashed" class="q-px-none" />
      </q-tabs>
    </template>
    <template #page>
      <q-tab-panels v-model="tab" class="q-px-sm">
        <q-tab-panel name="info">
          <div class="q-gutter-sm">
            <div class="q-mt-md">
              <span class="text-body2">{{ $t('field.email_address', 9) }}</span>
              <readonly-field v-for="eaddress in sortedEmailAddresses" :key="eaddress.email" :value="eaddress.email">
                <template #prepend>
                  <q-icon
                    v-if="eaddress.primary"
                    :name="eaddress.email.includes('++') ? iconEmailWarning : iconEmailPrimary"
                    color="dark"
                    size="xs"
                  />
                  <q-icon v-else :name="iconEmail" color="grey-4" size="xs" />
                </template>
              </readonly-field>
            </div>
          </div>
        </q-tab-panel>
        <q-tab-panel name="remarks">
          <remarks-view :api-endpoint="props.obj.rel_remarks" />
        </q-tab-panel>
        <q-tab-panel name="updated_by">
          <updated-by-view :obj="obj" />
        </q-tab-panel>
      </q-tab-panels>
    </template>
    <template #footer>
      <dialog-footer v-if="tab == 'info'">
        <template #left>
          <form-btn
            @click="removeSupervisor"
            :loading="deleting"
            outline
            color="red"
            :label="$t('form.supervisor.delete')"
          />
        </template>
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';

import { api } from '@/axios';
import { confirm } from '@/dialog';
import { notify } from '@/notify';

import { useStore } from '../../store.js';

import DialogForm from '@/components/forms/DialogForm.vue';
import DialogFooter from '@/components/DialogFooter.vue';
import ReadonlyField from '@/components/forms/ReadonlyField.vue';
import UpdatedByView from '@/components/forms/UpdatedByView.vue';
import RemarksView from '@/components/rel/RemarksView.vue';
import FormBtn from '@/components/buttons/FormBtn.vue';

import {
  iconChat,
  iconEmail,
  iconEmailPrimary,
  iconEmailWarning,
  iconInfo,
  iconSupervisor,
  iconTimeDashed,
} from '@/icons';

const emit = defineEmits(['delete:obj']);

const props = defineProps<{
  obj: Contact;
}>();

const { t } = useI18n();
const store = useStore();

const tab = ref<string>('info');
const deleting = ref<boolean>(false);
const obj = ref<Contact>(props.obj);

const sortedEmailAddresses = computed<EmailAddressObject[]>(() => {
  return [...obj.value.email_addresses].sort((a, b) => {
    return a.email.localeCompare(b.email);
  });
});

function removeSupervisor() {
  if (deleting.value) return;

  confirm(t('form.supervisor.confirm_delete', { name: obj.value.user.name }), () => {
    deleting.value = true;

    api
      .delete(obj.value.self)
      .then(() => {
        store.deleteObj('supervisor', obj.value);
        notify.success(t('form.supervisor.deleted'));
        emit('delete:obj');
      })
      .catch((error) => {
        console.error('Error deleting supervisor:', error);
      })
      .finally(() => {
        deleting.value = false;
      });
  });
}
</script>
