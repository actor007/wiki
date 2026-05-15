<!--
  管理后台侧边栏组件
  使用 Element Plus 菜单实现导航
-->
<template>
  <aside class="admin-sidebar">
    <div class="sidebar-logo">
      <span>📊 管理后台</span>
    </div>
    <el-menu
      :default-active="activeMenu"
      background-color="#304156"
      text-color="#bfcbd9"
      active-text-color="#409eff"
      router
    >
      <el-menu-item index="/admin/dashboard">
        <el-icon><DataAnalysis /></el-icon>
        <span>仪表盘</span>
      </el-menu-item>
      <el-menu-item index="/chat">
        <el-icon><ChatDotRound /></el-icon>
        <span>智能问答</span>
      </el-menu-item>
      <el-menu-item index="/admin/users">
        <el-icon><UserFilled /></el-icon>
        <span>用户管理</span>
      </el-menu-item>
      <el-menu-item index="/admin/knowledge">
        <el-icon><Document /></el-icon>
        <span>知识库管理</span>
      </el-menu-item>
      <el-menu-item index="/admin/logs">
        <el-icon><Tickets /></el-icon>
        <span>操作日志</span>
      </el-menu-item>
    </el-menu>
  </aside>
</template>

<script setup>
/**
 * AdminSidebar 管理后台侧边栏组件
 */
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style scoped>
.sidebar-logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  font-weight: bold;
  border-bottom: 1px solid rgba(255,255,255,0.1);
}
.admin-sidebar .el-menu {
  border-right: none;
}
</style>
