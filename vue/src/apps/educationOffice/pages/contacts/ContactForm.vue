<template>
  <dialog-form :icon="iconContact" :title="obj.user.name">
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
            <readonly-field v-if="obj.Place" :label="$t('place')" :value="obj.Place?.name" />
            <div class="row q-col-gutter-lg q-pt-sm">
              <q-checkbox v-if="!adminOnly" v-model="obj.is_mentor" :label="t('mentor')" class="col-6 col-md-2" />
              <q-checkbox v-if="adminOnly" :model-value="true" :label="t('admin')" class="col-6 col-md-2" disable />
              <q-checkbox v-else v-model="obj.is_admin" :label="t('admin')" class="col-6 col-md-2" />
            </div>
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
                  <q-icon
                    v-else
                    @click="changeContactPrimaryEmail(eaddress.email)"
                    :name="iconEmail"
                    color="grey-4"
                    size="xs"
                    class="cursor-pointer"
                  />
                </template>
                <template #append>
                  <q-icon
                    v-if="!eaddress.primary"
                    @click="deleteContactEmail(eaddress.email)"
                    color="red"
                    :name="iconDelete"
                    size="xs"
                    class="cursor-pointer"
                  />
                </template>
              </readonly-field>
              <q-input
                :placeholder="$t('form.contact.email.add')"
                v-model.trim="newEmail"
                type="email"
                dense
                class="use-default-q-btn"
              >
                <template #append>
                  <micro-form-btn
                    :loading="addingEmail"
                    @click="addContactEmail"
                    :icon="iconAddBox"
                    color="ugent"
                    size="xs"
                  />
                </template>
              </q-input>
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
          <form-btn @click="removeContact" :loading="deleting" outline color="red" :label="$t('form.contact.delete')" />
        </template>
        <form-btn
          @click="welcomeContact"
          :loading="sendingWelcome"
          outline
          color="ugent"
          :label="$t('form.send_welcome_email')"
        />
        <form-btn @click="save" :loading="saving" unelevated color="ugent" :label="$t('form.contact.save')" />
      </dialog-footer>
    </template>
  </dialog-form>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { storeToRefs } from 'pinia';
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
import MicroFormBtn from '@/components/buttons/MicroFormBtn.vue';

import {
  iconAddBox,
  iconChat,
  iconContact,
  iconDelete,
  iconEmail,
  iconEmailPrimary,
  iconEmailWarning,
  iconInfo,
  iconTimeDashed,
} from '@/icons';

const emit = defineEmits(['delete:obj']);

const props = defineProps<{
  obj: Contact;
  adminOnly?: boolean;
}>();

const { t } = useI18n();
const store = useStore();
const { project } = storeToRefs(store);

const tab = ref<string>('info');
const obj = ref<Contact>(props.obj);
const newEmail = ref<string>('');
const addingEmail = ref<boolean>(false);
const saving = ref<boolean>(false);
const sendingWelcome = ref<boolean>(false);
const deleting = ref<boolean>(false);

// A contact of an umbrella place is an admin and never a mentor, so the mentor flag
// is not offered and is cleared on save.
const adminOnly = computed<boolean>(() => !!props.adminOnly || !!props.obj.Place?.is_umbrella);

const sortedEmailAddresses = computed<EmailAddressObject[]>(() => {
  return [...obj.value.email_addresses].sort((a, b) => {
    return a.email.localeCompare(b.email);
  });
});

function save() {
  if (saving.value) return;

  saving.value = true;

  const data = {
    ...obj.value,
    user_id: obj.value.user.id,
    // A contact of an umbrella place is an admin and never a mentor, even when the
    // stored contact still carries a legacy flag.
    ...(adminOnly.value ? { is_admin: true, is_mentor: false } : {}),
  };

  api
    .put(obj.value.self, data)
    .then((res) => {
      obj.value.updated_at = res.data.updated_at;
      obj.value.updated_by = res.data.updated_by;
      store.updateObj('contact', obj.value);
      notify.success(t('form.contact.saved'));
    })
    .catch((error) => {
      console.error('Error saving contact:', error);
    })
    .finally(() => {
      saving.value = false;
    });
}

function removeContact() {
  if (deleting.value) return;

  confirm(t('form.contact.confirm_delete', { name: obj.value.user.name }), () => {
    deleting.value = true;

    api
      .delete(obj.value.self)
      .then(() => {
        store.deleteObj('contact', obj.value);
        notify.success(t('form.contact.deleted'));
        emit('delete:obj');
      })
      .catch((error) => {
        console.error('Error deleting contact:', error);
      })
      .finally(() => {
        deleting.value = false;
      });
  });
}

function welcomeContact() {
  if (sendingWelcome.value) return;

  sendingWelcome.value = true;

  const data = {
    project_id: project.value?.id || null,
  };

  api
    .post(`${obj.value.self}invite/`, data)
    .then(() => {
      notify.success(t('form.contact.create.welcome_email_sent'));
    })
    .catch((error) => {
      console.error('Error sending welcome email:', error);
    })
    .finally(() => {
      sendingWelcome.value = false;
    });
}

function addContactEmail() {
  if (!newEmail.value || addingEmail.value) return;

  addingEmail.value = true;

  api
    .post(`${obj.value.self}add_email/`, {
      email: newEmail.value,
    })
    .then((res) => {
      obj.value.email_addresses = res.data.email_addresses;
      newEmail.value = '';
      store.updateObj('contact', res.data);
      notify.success(t('form.contact.email.added'));
    })
    .catch((error) => {
      // Error is already handled by the API interceptor, but we need to ensure loading state is reset
      console.error('Error adding email:', error);
    })
    .finally(() => {
      addingEmail.value = false;
    });
}

function deleteContactEmail(email: string) {
  confirm(t('form.contact.email.confirm_delete', { email: email }), () => {
    api
      .post(`${obj.value.self}delete_email/`, {
        email: email,
      })
      .then(() => {
        obj.value.email_addresses = obj.value.email_addresses.filter((e) => e.email !== email);
        notify.success(t('form.contact.email.deleted'));
      });
  });
}

function changeContactPrimaryEmail(email: string) {
  confirm(t('form.contact.email.confirm_change_primary', { email: email, name: obj.value.user.name }), () => {
    api
      .post(`${obj.value.self}change_primary_email/`, {
        email: email,
      })
      .then((res) => {
        obj.value.email_addresses = res.data.email_addresses;
        store.updateObj('contact', res.data);
        notify.success(t('form.contact.email.changed_primary'));
      });
  });
}
</script>
