import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '@/composables/useAuth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/pages/login/LoginPage.vue'),
      meta: { title: 'Anmelden', public: true },
    },
    {
      path: '/',
      name: 'dashboard',
      component: () => import('@/pages/dashboard/DashboardPage.vue'),
      meta: { title: 'Checkliste' },
    },
    { path: '/:rest(.*)*', redirect: { name: 'dashboard' } },
  ],
})

router.beforeEach((to) => {
  const { user } = useAuth()
  if (!to.meta.public && !user.value) return { name: 'login', query: { next: to.fullPath } }
  if (to.name === 'login' && user.value) return { name: 'dashboard' }
})

router.afterEach((to) => {
  document.title = `${to.meta.title} · Wohnungsakte`
})

export default router
