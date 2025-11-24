import 'vite/modulepreload-polyfill';

import { createApp, h } from 'vue';
import { createRouter, createWebHashHistory, RouteRecordRaw } from 'vue-router';
import { createPinia } from 'pinia';
import { createInertiaApp } from '@inertiajs/vue3';
import { Quasar, Dialog, Notify } from 'quasar';
import * as Sentry from '@sentry/vue';
import { AxiosError } from 'axios';

import langNl from 'quasar/lang/nl';
import symSharp from 'quasar/icon-set/svg-material-symbols-sharp';

import { axios, api } from './axios';
import { createI18n, messages } from './i18n';
import { notify } from './notify';
import { storage } from './storage';

declare module '@vue/runtime-core' {
  interface ComponentCustomProperties {
    $lang: 'en' | 'nl';
  }
}

// See https://sentry.io/tropela/tropela-app/getting-started/javascript-vue/

const PRELOAD_ERRORS = [
  /Loading chunk/i,
  /Failed to fetch dynamically imported module/i,
  /Error loading dynamically imported module/i,
  /Importing a module script failed/i,
  /Unable to preload CSS/i,
  /'text\/html' is not a valid JavaScript MIME type/i,
];

const SHARE_ABORT_ERRORS = [
  /AbortError: Share canceled/i,
  /AbortError: Abort due to cancellation of share/i,
  /AbortError: The operation was aborted/i,
];

const STORAGE_ERRORS = [/The operation is insecure/i, /Failed to read the 'localStorage'/i];

const bootApp = (routes: RouteRecordRaw[]) => {
  createInertiaApp({
    resolve: () => {
      return import('./layouts/MainLayout.vue' as string);
    },
    setup({ el, App, props, plugin }) {
      // locale
      storage.set('metis.locale', props.initialPage.props.django_locale);

      // i18n
      const i18n = createI18n({
        legacy: false,
        locale: props.initialPage.props.django_locale as string,
        fallbackLocale: {
          default: ['en'],
        },
        messages,
      });

      // router
      const Router = createRouter({
        history: createWebHashHistory(),
        routes,
      });

      // pinia
      const Store = createPinia();

      // app
      const app = createApp({ render: () => h(App, props) });
      app.use(plugin);
      app.use(Quasar, {
        lang: props.initialPage.props.django_locale === 'nl' ? langNl : undefined,
        plugins: { Dialog, Notify },
        iconSet: symSharp,
      });
      app.use(Router);
      app.use(Store);
      app.use(i18n);

      // make $lang available in all components
      app.config.globalProperties.$lang = props.initialPage.props.django_locale as 'en' | 'nl';

      // axios
      api.interceptors.request.use(
        (config) => {
          if (['post', 'put', 'patch', 'delete'].includes(config.method?.toLowerCase() || '')) {
            config.headers['X-CSRFTOKEN'] = props.initialPage.props.django_csrf_token;
          }
          config.headers['Accept-Language'] = props.initialPage.props.django_locale;
          return config;
        },
        (error) => {
          return Promise.reject(error);
        },
      );
      api.interceptors.response.use(
        (res) => res,
        (error) => {
          // Handle authentication errors (401 Unauthorized or 403 with authentication message)
          const authMessages = ['Authenticatiegegevens', 'Authentication credentials'];
          const isAuthError =
            error.response?.status === 401 ||
            (error.response?.status === 403 && authMessages.some((msg) => error.response?.data?.detail?.includes(msg)));

          if (isAuthError) {
            notify.create({
              type: 'warning',
              message:
                error.response?.data?.detail || 'Your session has expired. Please reload the page to log in again.',
              timeout: 0,
              actions: [
                {
                  label: 'Reload',
                  color: 'grey-8',
                  handler: () => {
                    window.location.reload();
                  },
                },
              ],
            });
            return Promise.reject(error);
          }

          notify.apiError(error);
          return Promise.reject(error);
        },
      );
      app.config.globalProperties.$axios = axios;
      app.config.globalProperties.$api = api;

      if (!props.initialPage.props.django_debug && props.initialPage.props.sentry_vue_dsn) {
        // sentry
        Sentry.init({
          app,
          dsn: props.initialPage.props.sentry_vue_dsn as string,
          release: props.initialPage.props.git_commit_hash as string,
          environment: props.initialPage.props.django_env as string,
          integrations: [Sentry.browserTracingIntegration({ router: Router })],
          tracesSampleRate: 0.1,
          tracePropagationTargets: ['localhost', 'metis.ugent.be', /^\//],
          // Ignore some errors: https://docs.sentry.io/platforms/javascript/configuration/filtering/
          // - ResizeObserver loop errors
          // - 'vite:preloadError` equivalent errors
          ignoreErrors: ['ResizeObserver loop', ...PRELOAD_ERRORS, ...SHARE_ABORT_ERRORS, ...STORAGE_ERRORS],
          beforeSend(event, hint) {
            // ignore AxiosError on beforeSend, as these, if critical, are already caught by the API server
            if (hint.originalException instanceof AxiosError) {
              return null;
            }
            return event;
          },
          // VueOptions: suppress reporting of all props data
          attachProps: false,
        });

        // send user id
        if (props.initialPage.props.django_user) {
          Sentry.setUser({
            id: (props.initialPage.props.django_user as DjangoAuthenticatedUser).id.toString(),
          });
        }
      }

      // mount
      app.mount(el);
    },
  });
};

export { bootApp };
