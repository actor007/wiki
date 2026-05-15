/**
 * Vue Router 路由配置
 * 定义页面路由、路由守卫（权限验证）
 */
import { createRouter, createWebHistory } from 'vue-router'

/** 路由表 */
const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录', noAuth: true }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { title: '注册', noAuth: true }
  },
  {
    path: '/',
    redirect: '/chat'
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('@/views/QAChat.vue'),
    meta: { title: '智能问答' }
  },
  {
    path: '/knowledge',
    name: 'Knowledge',
    component: () => import('@/views/KnowledgeList.vue'),
    meta: { title: '知识库' }
  },
  {
    path: '/admin',
    redirect: '/admin/dashboard'
  },
  {
    path: '/admin/dashboard',
    name: 'AdminDashboard',
    component: () => import('@/views/AdminDashboard.vue'),
    meta: { title: '管理后台 - 仪表盘', role: 'admin' }
  },
  {
    path: '/admin/users',
    name: 'AdminUsers',
    component: () => import('@/views/AdminUsers.vue'),
    meta: { title: '管理后台 - 用户管理', role: 'admin' }
  },
  {
    path: '/admin/knowledge',
    name: 'AdminKnowledge',
    component: () => import('@/views/KnowledgeList.vue'),
    meta: { title: '管理后台 - 知识库管理', role: 'admin' }
  },
  {
    path: '/admin/logs',
    name: 'AdminLogs',
    component: () => import('@/views/AdminLogs.vue'),
    meta: { title: '管理后台 - 操作日志', role: 'admin' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

/**
 * 全局路由守卫 - 验证登录状态和角色权限
 */
router.beforeEach((to, from, next) => {
  document.title = to.meta.title || '企业内部知识库问答系统'
  const token = localStorage.getItem('token')
  // 不需要认证的页面直接放行
  if (to.meta.noAuth) {
    if (token && (to.path === '/login' || to.path === '/register')) {
      // 已登录用户访问登录页，重定向到首页
      return next('/chat')
    }
    return next()
  }
  // 需要认证但未登录
  if (!token) {
    return next('/login')
  }
  // 需要管理员权限
  if (to.meta.role === 'admin') {
    const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')
    if (userInfo.role !== 'admin') {
      return next('/chat')
    }
  }
  next()
})

export default router
