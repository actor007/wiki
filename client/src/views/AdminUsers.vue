<!--
  用户管理页面（管理员专属）
  支持查看用户列表、修改角色、启用/禁用用户
-->
<template>
  <div class="page-container">
    <div class="page-header">
      <h2>用户管理</h2>
    </div>

    <!-- 搜索 -->
    <div class="card-box" style="margin-bottom:20px">
      <el-input
        v-model="keyword"
        placeholder="搜索用户名或真实姓名..."
        clearable
        @input="handleSearch"
        prefix-icon="Search"
        style="max-width:300px"
      />
    </div>

    <el-table :data="users" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="70" align="center" />
      <el-table-column prop="username" label="用户名" width="150" />
      <el-table-column prop="real_name" label="真实姓名" width="120" />
      <el-table-column prop="role" label="角色" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.role === 'admin' ? 'warning' : 'info'" size="small">
            {{ row.role === 'admin' ? '管理员' : '普通用户' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'" size="small">
            {{ row.status === 1 ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="注册时间" width="170" align="center">
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="最后登录" width="170" align="center">
        <template #default="{ row }">
          {{ formatTime(row.last_login) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" align="center" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="handleToggleRole(row)" :disabled="row.id === 1">
            {{ row.role === 'admin' ? '降为普通' : '升为管理' }}
          </el-button>
          <el-button
            size="small"
            :type="row.status === 1 ? 'danger' : 'success'"
            @click="handleToggleStatus(row)"
            :disabled="row.id === 1"
          >
            {{ row.status === 1 ? '禁用' : '启用' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div style="margin-top:20px;display:flex;justify-content:flex-end">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @change="fetchUsers"
      />
    </div>
  </div>
</template>

<script setup>
/**
 * AdminUsers 用户管理页面
 * 管理员可查看、搜索用户、切换角色、启停用户
 */
import { ref, onMounted } from 'vue'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

/**
 * 格式化时间
 * MySQL DATETIME 返回的格式已是 CST 时区正确时间，直接返回避免 new Date() 时区偏移
 */
function formatTime(str) {
  if (!str) return '-'
  if (typeof str === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(str)) {
    return str
  }
  try {
    const d = new Date(str)
    if (isNaN(d.getTime())) return str
    const pad = (n) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  } catch { return str }
}

/** 用户列表 */
const users = ref([])
const loading = ref(false)
const keyword = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

/**
 * 获取用户列表
 */
async function fetchUsers() {
  loading.value = true
  try {
    const res = await api.get('/admin/users', {
      params: { page: page.value, page_size: pageSize.value, keyword: keyword.value || undefined }
    })
    if (res.code === 200) {
      users.value = res.data.list || res.data || []
      total.value = res.data.total || 0
    }
  } finally {
    loading.value = false
  }
}

/** 搜索（防抖） */
let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { page.value = 1; fetchUsers() }, 300)
}

/**
 * 切换用户角色
 */
function handleToggleRole(row) {
  const newRole = row.role === 'admin' ? 'user' : 'admin'
  ElMessageBox.confirm(
    `确认将用户「${row.username}」的角色${newRole === 'admin' ? '升级为管理员' : '降为普通用户'}吗？`,
    '角色变更',
    { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
  ).then(async () => {
    const res = await api.put(`/admin/users/${row.id}`, { role: newRole })
    if (res.code === 200) {
      ElMessage.success('角色更新成功')
      fetchUsers()
    }
  }).catch(() => {})
}

/**
 * 切换用户启用/禁用状态
 */
function handleToggleStatus(row) {
  const newStatus = row.status === 1 ? 0 : 1
  const action = newStatus === 0 ? '禁用' : '启用'
  ElMessageBox.confirm(
    `确认${action}用户「${row.username}」吗？`,
    '状态变更',
    { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' }
  ).then(async () => {
    const res = await api.put(`/admin/users/${row.id}`, { status: newStatus })
    if (res.code === 200) {
      ElMessage.success(`${action}成功`)
      fetchUsers()
    }
  }).catch(() => {})
}

onMounted(() => {
  fetchUsers()
})
</script>
