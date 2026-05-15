<!--
  操作日志页面（管理员专属）
  查看用户问答记录和系统操作日志
-->
<template>
  <div class="page-container">
    <div class="page-header">
      <h2>操作日志</h2>
      <el-select v-model="logType" @change="fetchLogs" style="width:150px">
        <el-option label="问答记录" value="qa" />
        <el-option label="操作日志" value="system" />
      </el-select>
    </div>

    <!-- 问答记录表格 -->
    <el-table v-if="logType === 'qa'" :data="logs" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="70" align="center" />
      <el-table-column prop="username" label="用户" width="120" />
      <el-table-column prop="question" label="问题" min-width="250" show-overflow-tooltip />
      <el-table-column prop="answer" label="回答" min-width="300" show-overflow-tooltip />
      <el-table-column prop="sources" label="引用来源" width="150" show-overflow-tooltip>
        <template #default="{ row }">
          <span v-if="row.sources">{{ row.sources }}</span>
          <span v-else style="color:var(--text-placeholder)">无</span>
        </template>
      </el-table-column>
      <el-table-column label="时间" width="170" align="center">
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
        </template>
      </el-table-column>
    </el-table>

    <!-- 系统操作日志表格 -->
    <el-table v-else :data="logs" v-loading="loading" border stripe>
      <el-table-column prop="id" label="ID" width="70" align="center" />
      <el-table-column prop="username" label="操作人" width="120" />
      <el-table-column prop="action" label="操作类型" width="120">
        <template #default="{ row }">
          <el-tag
            :type="actionTagType(row.action)"
            size="small"
          >{{ row.action }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="detail" label="操作详情" min-width="300" show-overflow-tooltip />
      <el-table-column label="时间" width="170" align="center">
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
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
        @change="fetchLogs"
      />
    </div>
  </div>
</template>

<script setup>
/**
 * AdminLogs 操作日志页面
 * 管理员查看问答记录和系统操作日志
 */
import { ref, onMounted } from 'vue'
import api from '@/api'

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

/** 日志类型 */
const logType = ref('qa')
/** 日志列表 */
const logs = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

/**
 * 获取日志列表
 */
async function fetchLogs() {
  loading.value = true
  try {
    const endpoint = logType.value === 'qa' ? '/admin/history' : '/admin/logs'
    const res = await api.get(endpoint, {
      params: {
        page: page.value,
        page_size: pageSize.value
      }
    })
    if (res.code === 200) {
      logs.value = res.data.list || res.data || []
      total.value = res.data.total || 0
    }
  } finally {
    loading.value = false
  }
}

/**
 * 根据操作类型返回 Tag 颜色
 */
function actionTagType(action) {
  const map = {
    'login': 'success',
    'logout': 'info',
    'upload': 'primary',
    'delete': 'danger',
    'ask': 'warning',
    'register': 'success',
    'update_role': 'warning',
    'update_status': 'warning'
  }
  return map[action] || 'info'
}

onMounted(() => {
  fetchLogs()
})
</script>
