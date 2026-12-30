import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/Login.vue'),
    },
    {
      path: '/',
      component: () => import('@/layouts/MainLayout.vue'),
      redirect: '/dashboard',
      children: [
        { path: 'dashboard', name: 'Dashboard', component: () => import('@/views/dashboard/index.vue') },
        { path: 'flow/multi-dimension', name: 'MultiDimension', component: () => import('@/views/flow/MultiDimension.vue') },
        { path: 'flow/region-compare', name: 'RegionCompare', component: () => import('@/views/flow/RegionCompare.vue') },
        { path: 'flow/road-health', name: 'RoadHealth', component: () => import('@/views/flow/RoadHealth.vue') },
        { path: 'prediction/road', name: 'RoadPrediction', component: () => import('@/views/prediction/RoadPrediction.vue') },
        { path: 'prediction/heatmap', name: 'PredictionHeatmap', component: () => import('@/views/prediction/Heatmap.vue') },
        { path: 'prediction/alerts', name: 'PredictionAlerts', component: () => import('@/views/prediction/Alerts.vue') },
        { path: 'od/flow', name: 'ODFlow', component: () => import('@/views/od/FlowAnalysis.vue') },
        { path: 'od/trace', name: 'ODTrace', component: () => import('@/views/od/Trace.vue') },
        { path: 'od/report', name: 'ODReport', component: () => import('@/views/od/Report.vue') },
        { path: 'admin/data', name: 'DataManagement', component: () => import('@/views/admin/DataManagement.vue') },
        { path: 'admin/users', name: 'UserManagement', component: () => import('@/views/admin/PredictionData.vue') },
        { path: 'admin/prediction', redirect: '/admin/users' },
        { path: 'admin/config', name: 'SystemConfig', component: () => import('@/views/admin/Config.vue') },
      ],
    },
  ],
})

router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('token')
  if (to.path !== '/login' && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
