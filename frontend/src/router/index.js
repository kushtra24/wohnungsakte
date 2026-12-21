import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '@/composables/useAuth'

// meta.year: the page follows the tax year, so the header shows the year dropdown
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  // the chat scrolls to its messages itself
  scrollBehavior: (to, from, saved) => (to.name === 'chat' ? false : (saved ?? { top: 0 })),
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
      meta: { title: 'Checkliste', year: true },
    },
    {
      path: '/buchungen',
      name: 'bookings',
      component: () => import('@/pages/bookings/BookingsPage.vue'),
      meta: { title: 'Einnahmen & Ausgaben', year: true },
    },
    {
      path: '/afa',
      name: 'afa',
      component: () => import('@/pages/afa/AfaPage.vue'),
      meta: { title: 'AfA', year: true },
    },
    {
      path: '/fristen',
      name: 'deadlines',
      component: () => import('@/pages/deadlines/DeadlinesPage.vue'),
      meta: { title: 'Fristen', year: true },
    },
    {
      path: '/miete',
      name: 'rent',
      component: () => import('@/pages/rent/RentPage.vue'),
      meta: { title: 'Mieterhöhung', year: true },
    },
    {
      path: '/finanzonline',
      name: 'finanzonline',
      component: () => import('@/pages/finanzonline/FinanzOnlinePage.vue'),
      meta: { title: 'FinanzOnline', year: true },
    },
    {
      path: '/e1',
      name: 'e1',
      component: () => import('@/pages/tax-form/E1Page.vue'),
      meta: { title: 'E1', year: true, nav: 'dashboard' },
    },
    {
      path: '/e1b',
      name: 'e1b',
      component: () => import('@/pages/tax-form/E1bPage.vue'),
      meta: { title: 'E1b', year: true, nav: 'dashboard' },
    },
    {
      path: '/chat/:id(\\d+)?',
      name: 'chat',
      component: () => import('@/pages/chat/ChatPage.vue'),
      props: (route) => ({ id: Number(route.params.id) || null }),
      meta: { title: 'Chat' },
    },
    {
      path: '/eval',
      name: 'eval',
      component: () => import('@/pages/eval/EvalPage.vue'),
      meta: { title: 'Eval' },
    },
    {
      path: '/documents/:id(\\d+)',
      name: 'document',
      component: () => import('@/pages/document/DocumentPage.vue'),
      props: (route) => ({ id: Number(route.params.id) }),
      meta: { title: 'Dokument', nav: 'dashboard' },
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
  document.title = `${to.meta.title} · Woonaktis`
})

export default router
