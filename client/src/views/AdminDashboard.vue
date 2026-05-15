<!--
  管理后台仪表盘页面
  展示系统统计图表：用户数量、知识库文档数、问答次数、近期活跃度等
-->
<template>
  <div class="page-container">
    <h2 class="page-title">系统仪表盘</h2>

    <!-- 统计卡片 -->
    <el-row :gutter="20" style="margin-bottom:20px">
      <el-col :span="6" v-for="card in statCards" :key="card.title">
        <div class="stat-card" :style="{ borderTopColor: card.color }">
          <div class="stat-icon">
            <el-icon :size="36" :color="card.color"><component :is="card.icon" /></el-icon>
          </div>
          <div class="stat-info">
            <p class="stat-value">{{ card.value }}</p>
            <p class="stat-label">{{ card.title }}</p>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="20">
      <el-col :span="12">
        <div class="card-box chart-box">
          <h3 style="margin-bottom:16px">📈 近7天问答趋势</h3>
          <v-chart v-if="qaTrendReady" :option="qaTrendOption" style="height:300px" />
          <div v-else class="center-loading"><el-icon class="is-loading" :size="32"><Loading /></el-icon></div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="card-box chart-box">
          <h3 style="margin-bottom:16px">📊 文档类型分布</h3>
          <v-chart v-if="docTypeReady" :option="docTypeOption" style="height:300px" />
          <div v-else class="center-loading"><el-icon class="is-loading" :size="32"><Loading /></el-icon></div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
/**
 * AdminDashboard 管理后台仪表盘
 * 显示系统统计数据和可视化图表（基于 ECharts）
 */
import { ref, reactive, onMounted } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, PieChart } from 'echarts/charts'
import {
  TitleComponent, TooltipComponent, LegendComponent, GridComponent
} from 'echarts/components'
import VChart from 'vue-echarts'
import api from '@/api'

// 注册 ECharts 必要的组件
use([CanvasRenderer, LineChart, PieChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent])

/** 统计卡片数据 */
const statCards = ref([
  { title: '用户总数', value: 0, color: '#409eff', icon: 'UserFilled' },
  { title: '知识库文档', value: 0, color: '#67c23a', icon: 'Document' },
  { title: '今日问答', value: 0, color: '#e6a23c', icon: 'ChatDotRound' },
  { title: '向量数据', value: 0, color: '#f56c6c', icon: 'DataBoard' }
])

/** 图表就绪状态 */
const qaTrendReady = ref(false)
const docTypeReady = ref(false)

/** 问答趋势图表配置 */
const qaTrendOption = reactive({
  tooltip: { trigger: 'axis' },
  grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
  xAxis: { type: 'category', data: [], boundaryGap: false },
  yAxis: { type: 'value', minInterval: 1 },
  series: [{
    name: '问答次数',
    type: 'line',
    data: [],
    smooth: true,
    areaStyle: {
      color: {
        type: 'linear',
        x: 0, y: 0, x2: 0, y2: 1,
        colorStops: [
          { offset: 0, color: 'rgba(64,158,255,0.3)' },
          { offset: 1, color: 'rgba(64,158,255,0.05)' }
        ]
      }
    },
    itemStyle: { color: '#409eff' }
  }]
})

/** 文档类型分布图表配置 */
const docTypeOption = reactive({
  tooltip: { trigger: 'item' },
  legend: { bottom: '0%' },
  series: [{
    name: '文档类型',
    type: 'pie',
    radius: ['40%', '70%'],
    avoidLabelOverlap: false,
    itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
    label: { show: true, formatter: '{b}: {c}份' },
    emphasis: { label: { fontSize: 16, fontWeight: 'bold' } },
    data: []
  }]
})

/**
 * 加载仪表盘统计数据
 */
async function loadDashboardData() {
  try {
    const res = await api.get('/admin/dashboard')
    if (res.code === 200) {
      const d = res.data
      // 汇总卡片数据
      statCards.value[0].value = d.summary?.total_users || 0
      statCards.value[1].value = d.summary?.total_documents || 0
      statCards.value[2].value = d.summary?.total_qa || 0
      statCards.value[3].value = 0  // 向量数量由前端根据文档数估算

      // 更新问答趋势图 (daily_qa_stats)
      if (d.daily_qa_stats && d.daily_qa_stats.length) {
        qaTrendOption.xAxis.data = d.daily_qa_stats.map(i => i.date)
        qaTrendOption.series[0].data = d.daily_qa_stats.map(i => i.count)
        qaTrendReady.value = true
      } else {
        qaTrendOption.xAxis.data = ['暂无数据']
        qaTrendOption.series[0].data = [0]
        qaTrendReady.value = true
      }

      // 更新文档类型分布 (doc_category_stats)
      if (d.doc_category_stats && d.doc_category_stats.length) {
        docTypeOption.series[0].data = d.doc_category_stats.map(item => ({
          name: item.name || item.category_name || '未分类',
          value: item.count || item.doc_count || 0
        }))
        docTypeReady.value = true
      } else {
        docTypeOption.series[0].data = [{ name: '暂无数据', value: 0 }]
        docTypeReady.value = true
      }
    }
  } catch (e) {
    // 错误已在拦截器中处理
    // 仍然显示空的图表
    qaTrendOption.xAxis.data = ['暂无数据']
    qaTrendOption.series[0].data = [0]
    qaTrendReady.value = true
    docTypeOption.series[0].data = [{ name: '暂无数据', value: 0 }]
    docTypeReady.value = true
  }
}

onMounted(() => {
  loadDashboardData()
})
</script>

<style scoped>
.page-title {
  font-size: 20px;
  font-weight: 600;
  margin-bottom: 20px;
  color: var(--text-primary);
}

/* 统计卡片 */
.stat-card {
  background: var(--bg-white);
  border-radius: var(--border-radius);
  padding: 24px;
  display: flex;
  align-items: center;
  gap: 20px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
  border-top: 4px solid;
  cursor: default;
  transition: transform 0.2s;
}
.stat-card:hover {
  transform: translateY(-2px);
}
.stat-icon {
  flex-shrink: 0;
}
.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
}
.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}

/* 图表容器 */
.chart-box {
  min-height: 360px;
}
</style>
