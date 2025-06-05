import { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    path: '',
    redirect: { name: 'tasks' },
    strict: true,
    components: {
      default: () => import('./StudentAreaApp.vue'),
      drawer: () => import('./StudentAreaMenu.vue'),
    },
    children: [
      {
        path: 'internships/',
        name: 'internships',
        strict: true,
        component: () => import('./pages/internships/InternshipsPage.vue'),
      },
      {
        path: 'certificates/',
        name: 'certificates',
        strict: true,
        component: () => import('./pages/certificates/CertificatesPage.vue'),
      },
      {
        path: 'documents/',
        name: 'documents',
        strict: true,
        component: () => import('./pages/documents/DocumentsPage.vue'),
      },
      {
        path: 'planning/',
        name: 'planning',
        strict: true,
        component: () => import('./pages/planning/PlanningPage.vue'),
      },
      {
        path: 'tasks/',
        name: 'tasks',
        strict: true,
        component: () => import('./pages/tasks/TasksPage.vue'),
      },
      {
        path: 'infofiche/',
        name: 'infoSheet',
        strict: true,
        component: () => import('./pages/InfoSheetPage.vue'),
      },
    ],
  },
];

export default routes;
