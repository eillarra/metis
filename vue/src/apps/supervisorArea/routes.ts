import { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    path: '',
    redirect: { name: 'planning' },
    strict: true,
    components: {
      default: () => import('./SupervisorAreaApp.vue'),
      drawer: () => import('./SupervisorAreaMenu.vue'),
    },
    children: [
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
    ],
  },
];

export default routes;
