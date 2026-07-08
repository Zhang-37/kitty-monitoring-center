import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
import DashboardMobile from '../views/DashboardMobile.vue'

export const MOBILE_BREAKPOINT = 768

export function isMobileViewport() {
  return typeof window !== 'undefined' && window.innerWidth < MOBILE_BREAKPOINT
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: () => (isMobileViewport() ? '/mobile' : '/desktop'),
    },
    {
      path: '/desktop',
      name: 'desktop',
      component: Dashboard,
      meta: { layout: 'desktop' },
    },
    {
      path: '/mobile',
      name: 'mobile',
      component: DashboardMobile,
      meta: { layout: 'mobile' },
    },
  ],
})

router.afterEach((to) => {
  const isMobile = to.meta.layout === 'mobile'
  document.documentElement.classList.toggle('mobile-route', isMobile)
  document.documentElement.classList.toggle('desktop-route', !isMobile)
  document.body.classList.toggle('mobile-route', isMobile)
  document.body.classList.toggle('desktop-route', !isMobile)
})

export default router
