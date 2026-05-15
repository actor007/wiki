<!--
  知识库管理页面
  支持文档上传、删除、搜索功能
-->
<template>
  <div class="page-container">
    <div class="page-header">
      <h2>{{ isAdminPage ? '知识库管理' : '知识库' }}</h2>
      <div v-if="isAdminPage" style="display:flex;gap:12px;align-items:center">
        <el-select
          v-model="uploadCategoryId"
          placeholder="选择分类"
          style="width:160px"
          clearable
        >
          <el-option
            v-for="cat in categories"
            :key="cat.id"
            :label="cat.name"
            :value="cat.id"
          />
        </el-select>
        <el-upload
          ref="uploadRef"
          action="/api/knowledge/documents/upload"
          :headers="uploadHeaders"
          :data="uploadData"
          :on-success="handleUploadSuccess"
          :on-error="handleUploadError"
          :show-file-list="false"
          :auto-upload="true"
          accept=".txt,.pdf,.docx,.md,.csv,.json"
        >
          <el-button type="primary" :disabled="!uploadCategoryId">
            <el-icon><Upload /></el-icon> 上传文档
          </el-button>
        </el-upload>
      </div>
    </div>

    <!-- 搜索栏 -->
    <div class="card-box" style="margin-bottom:20px">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索文档标题或内容..."
        clearable
        @input="handleSearch"
        prefix-icon="Search"
        style="max-width:400px"
      />
    </div>

    <!-- 文档列表 -->
    <el-table
      :data="documents"
      v-loading="loading"
      border
      stripe
      style="width:100%"
      empty-text="暂无文档"
    >
      <el-table-column prop="id" label="ID" width="70" align="center" />
      <el-table-column prop="title" label="标题" min-width="200">
        <template #default="{ row }">
          <span style="font-weight:500">{{ row.title }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="file_type" label="类型" width="90" align="center">
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ row.file_type?.toUpperCase() }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="category_name" label="分类" width="120">
        <template #default="{ row }">
          <el-tag size="small" type="success">{{ row.category_name || '未分类' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="content_length" label="内容长度" width="100" align="center" />
      <el-table-column prop="created_at" label="上传时间" width="190">
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180" align="center" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" link @click="handleView(row)">查看</el-button>
          <el-button
            size="small"
            type="danger"
            link
            @click="handleDelete(row)"
            v-if="isAdminPage"
          >删除</el-button>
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
        @change="fetchDocuments"
      />
    </div>

    <!-- 文档查看对话框 -->
    <el-dialog v-model="dialogVisible" :title="currentDoc?.title" width="700px" destroy-on-close>
      <div v-loading="viewLoading" style="max-height:500px;overflow-y:auto;white-space:pre-wrap;line-height:1.8">
        {{ currentDoc?.content || '暂无内容' }}
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
/**
 * KnowledgeList 知识库管理页面
 * 管理员和普通用户均可访问，管理员额外有删除权限
 */
import { ref, computed, onMounted } from 'vue'
import { Upload } from '@element-plus/icons-vue'
import { useRoute } from 'vue-router'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
/** 是否是管理后台页面 */
const isAdminPage = computed(() => route.path.includes('/admin'))

/** 文档列表 */
const documents = ref([])
/** 加载状态 */
const loading = ref(false)
/** 搜索关键词 */
const searchKeyword = ref('')
/** 分页参数 */
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
/** 对话框 */
const dialogVisible = ref(false)
const currentDoc = ref(null)

/** 上传相关 */
const uploadRef = ref(null)
const uploadCategoryId = ref(null)
const categories = ref([])

/** 上传附带参数 */
const uploadData = computed(() => ({
  category_id: uploadCategoryId.value
}))

/** 上传请求头（携带 JWT 令牌） */
const uploadHeaders = computed(() => ({
  Authorization: `Bearer ${localStorage.getItem('token')}`
}))

/**
 * 获取文档列表
 */
async function fetchDocuments() {
  loading.value = true
  try {
    const res = await api.get('/knowledge/documents', {
      params: {
        page: page.value,
        page_size: pageSize.value,
        keyword: searchKeyword.value || undefined
      }
    })
    if (res.code === 200) {
      documents.value = res.data.list || res.data || []
      total.value = res.data.total || 0
    }
  } finally {
    loading.value = false
  }
}

/** 搜索防抖 */
let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    fetchDocuments()
  }, 300)
}

/** 加载分类列表 */
async function fetchCategories() {
  try {
    const res = await api.get('/knowledge/categories')
    if (res.code === 200) {
      categories.value = res.data || []
    }
  } catch { /* 静默处理 */ }
}

/**
 * 格式化时间为 yyyy-MM-dd HH:mm:ss
 * MySQL DATETIME 返回的格式已是 CST 时区的正确时间字符串，直接返回
 * 避免 new Date() 将无时区后缀的字符串当作 UTC 导致偏差 8 小时
 */
function formatTime(val) {
  if (!val) return '-'
  if (typeof val === 'string' && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(val)) {
    return val
  }
  const d = new Date(val)
  if (isNaN(d.getTime())) return val
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

/** 上传成功回调 */
function handleUploadSuccess(response) {
  if (response.code === 200) {
    ElMessage.success('文档上传并向量化成功！')
    uploadCategoryId.value = null
    uploadRef.value?.clearFiles()
    fetchDocuments()
  } else {
    ElMessage.error(response.message || '上传失败')
  }
}

/** 上传失败回调 */
function handleUploadError() {
  ElMessage.error('上传失败，请重试')
}

/** 查看文档内容（调用详情接口获取完整内容） */
const viewLoading = ref(false)
async function handleView(row) {
  viewLoading.value = true
  dialogVisible.value = true
  try {
    const res = await api.get(`/knowledge/documents/${row.id}`)
    if (res.code === 200) {
      currentDoc.value = res.data.document || res.data
    } else {
      currentDoc.value = row
    }
  } catch {
    currentDoc.value = row
  } finally {
    viewLoading.value = false
  }
}

/**
 * 删除文档（仅管理员）
 */
function handleDelete(row) {
  ElMessageBox.confirm(`确定要删除文档「${row.title}」吗？删除后向量库中的数据也会同步清理。`, '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    const res = await api.delete(`/knowledge/documents/${row.id}`)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      fetchDocuments()
    }
  }).catch(() => {})
}

onMounted(() => {
  fetchDocuments()
  fetchCategories()
})
</script>
