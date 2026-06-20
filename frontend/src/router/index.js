import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/HomeView.vue'),
  },
  {
    path: '/paper/:id',
    name: 'Paper',
    component: () => import('@/views/PaperView.vue'),
  },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
