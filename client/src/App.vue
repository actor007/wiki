<!--
  根组件 App.vue
  根据路由判断显示认证页面 或 管理后台布局 或 普通用户布局
-->
<template>
  <div id="app-root">
    <!-- 认证页面（登录/注册）不包裹布局 -->
    <router-view v-if="isAuthPage" />

    <!-- 管理员后台布局 -->
    <div v-else-if="isAdmin" class="admin-layout">
      <AdminSidebar />
      <div class="admin-main">
        <header class="admin-header">
          <div>
            <h3>企业内部知识库问答系统 - 管理后台</h3>
          </div>
          <div class="header-right">
            <el-tag type="warning" size="small">管理员</el-tag>
            <span class="user-name">{{ userStore.userInfo?.real_name || userStore.userInfo?.username }}</span>
            <el-button type="danger" size="small" @click="handleLogout" plain>退出</el-button>
          </div>
        </header>
        <main class="admin-content">
          <router-view />
        </main>
      </div>
    </div>

    <!-- 普通用户布局 -->
    <div v-else class="normal-layout">
      <header class="normal-header">
        <div class="header-left">
          <h3>企业内部知识库问答系统</h3>
          <el-menu mode="horizontal" :default-active="currentPath" router :ellipsis="false">
            <el-menu-item index="/chat">💬 智能问答</el-menu-item>
            <el-menu-item index="/knowledge">📚 知识库</el-menu-item>
          </el-menu>
        </div>
        <div class="header-right">
          <span>{{ userStore.userInfo?.real_name || userStore.userInfo?.username }}</span>
          <el-button type="danger" size="small" @click="handleLogout" plain>退出</el-button>
        </div>
      </header>
      <main class="normal-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
/**
 * App 根组件
 * 提供认证页面 / 管理员后台 / 普通用户 三种布局切换
 */
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import AdminSidebar from '@/components/AdminSidebar.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

/** 认证相关页面 */
const isAuthPage = computed(() => ['Login', 'Register'].includes(route.name))
/** 是否是管理员 */
const isAdmin = computed(() => userStore.isAdmin)
/** 当前激活的菜单路径 */
const currentPath = computed(() => route.path)

/** 退出登录 */
function handleLogout() {
  userStore.logout()
  router.push('/login')
}

// 恢复用户状态
userStore.restoreUser()
</script>

<style scoped>
/* 普通用户布局 */
.normal-layout {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.normal-header {
  height: 60px;
  background: #fff;
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
}
.normal-header .header-left {
  display: flex;
  align-items: center;
  gap: 40px;
}
.normal-header h3 {
  font-size: 18px;
  color: var(--primary-color);
  white-space: nowrap;
}
.normal-header .el-menu {
  border-bottom: none;
}
.normal-content {
  flex: 1;
  overflow: hidden;
  background: var(--bg-color);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.user-name {
  color: var(--text-regular);
}
</style>
