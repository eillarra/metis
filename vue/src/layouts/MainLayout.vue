<template>
  <div class="container">
    <q-layout view="hhh lpR fff">
      <q-header class="row ugent__header bg-white">
        <q-toolbar class="col-3 col-md-2 bg-white q-pl-none">
          <a href="/" class="q-mr-sm">
            <img v-if="django_locale == 'nl'" src="@/assets/ugent.svg" class="logo q-mr-sm" />
            <img v-else src="@/assets/ugent_en.svg" class="logo q-mr-sm" />
          </a>
        </q-toolbar>
        <q-toolbar
          class="col-9 col-md-10 text-white q-pl-md q-pb-sm bg-ugent"
          :class="{ 'q-pl-lg': $q.screen.gt.sm, 'bg-ge': django_env == 'staging' }"
          style="align-items: flex-end"
        >
          <h2 class="text-uppercase q-ma-none">Metis</h2>
          <div
            class="absolute-top-right header-links text-white q-py-sm q-px-md q-gutter-x-lg"
            :class="{ 'q-py-md q-px-lg': $q.screen.gt.sm }"
          >
            <a v-if="django_user && django_user.is_staff" href="/admin/">Admin</a>
            <user-menu v-if="django_user" :user="django_user" />
            <a v-else href="/u/ugent/login/"
              >{{ $t('user_menu.login') }} <q-icon :name="iconLogin" size="xxs"></q-icon
            ></a>
            <locale-menu :locale="django_locale" :csrfToken="django_csrf_token" />
          </div>
        </q-toolbar>
      </q-header>

      <q-drawer
        show-if-above
        v-model="leftDrawer"
        :side="$q.screen.lt.md ? 'right' : 'left'"
        :elevated="$q.screen.lt.md"
        class="q-pt-lg text-weight-medium"
        :width="210"
      >
        <router-view name="drawer" />
      </q-drawer>

      <q-page-container>
        <q-btn
          v-show="$q.screen.lt.md"
          @click="leftDrawer = !leftDrawer"
          flat
          :icon="iconMenu"
          color="ugent"
          class="float-right q-ml-md"
          size="13px"
        ></q-btn>
        <router-view />
        <div class="q-py-lg" />
      </q-page-container>

      <q-footer
        class="ugent__footer bg-ugent text-white q-py-lg q-mt-xl full-width q-px-md"
        :class="{ 'q-pl-lg': $q.screen.gt.sm, 'bg-ge': django_env == 'staging' }"
      >
        <div class="row justify-between text-body2">
          <div class="col-12 col-md">
            <p>
              {{ $t('version') }}&nbsp;<a
                v-if="git_commit_hash && django_user && django_user.is_staff"
                :href="`https://github.com/eillarra/metis/tree/${git_commit_hash}`"
                >{{ version }}</a
              ><span v-else>{{ version }}</span>
            </p>
          </div>
          <div class="col-12 col-md-9 q-pr-sm">
            <ul :class="{ 'text-right q-gutter-x-md': $q.screen.gt.sm }">
              <li :class="{ inline: $q.screen.gt.sm }">
                <a :href="`mailto:${helpdeskEmail}`">Feedback</a>
              </li>
              <li :class="{ inline: $q.screen.gt.sm }">
                <a
                  :href="
                    django_locale == 'nl'
                      ? 'https://www.ugent.be/nl/univgent/privacy'
                      : 'https://www.ugent.be/en/ghentuniv/privacy/privacystatement.htm'
                  "
                  target="_blank"
                  rel="noopener"
                  >Privacy</a
                >
              </li>
              <li :class="{ inline: $q.screen.gt.sm }">
                <span
                  >&copy; {{ year }}
                  <a :href="`https://www.ugent.be/ge/${django_locale}`" target="_blank" rel="noopener">{{ $t('ge') }}</a
                  >, <span class="text-no-wrap">{{ $t('ugent') }}</span></span
                >
              </li>
            </ul>
          </div>
        </div>
      </q-footer>
    </q-layout>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { usePage } from '@inertiajs/vue3';

import LocaleMenu from '@/components/LocaleMenu.vue';
import UserMenu from '@/components/UserMenu.vue';

import { iconLogin, iconMenu } from '@/icons';

const page = usePage();

// Get props from Inertia page instead of direct props
const django_csrf_token = computed(() => (page.props?.django_csrf_token as string) || '');
const django_debug = computed(() => (page.props?.django_debug as boolean) || false);
const django_env = computed(() => (page.props?.django_env as string) || 'production');
const django_locale = computed(() => (page.props?.django_locale as string) || 'en');
const django_user = computed(() => (page.props?.django_user as DjangoAuthenticatedUser | null) || null);
const git_commit_hash = computed(() => (page.props?.git_commit_hash as string | null) || null);

const version = computed(() => git_commit_hash.value?.substring(0, 7) || 'DEV');
const helpdeskEmail = 'helpdesk.metis@ugent.be';
const year = new Date().getFullYear();

const leftDrawer = ref(false);
</script>
