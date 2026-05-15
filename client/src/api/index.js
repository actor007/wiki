/**
 * API 请求层
 * 基于 axios 封装，包含请求/响应拦截器、JWT 令牌自动注入等
 */
import axios from 'axios'
import { ElMessage } from 'element-plus'

/** 创建 axios 实例 */
const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' }
})

/**
 * 请求拦截器 - 自动注入 JWT 令牌
 */
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

/**
 * 响应拦截器 - 统一处理错误
 */
api.interceptors.response.use(
  (response) => {
    // SSE 流式响应直接返回
    if (response.config.responseType === 'stream' || response.headers['content-type']?.includes('text/event-stream')) {
      return response
    }
    const data = response.data
    if (data.code !== undefined && data.code !== 200) {
      ElMessage.error(data.message || '请求失败')
      if (data.code === 401) {
        localStorage.clear()
        window.location.href = '/login'
      }
      return Promise.reject(new Error(data.message))
    }
    return data
  },
  (error) => {
    if (error.response?.status === 401) {
      localStorage.clear()
      window.location.href = '/login'
    }
    ElMessage.error(error.response?.data?.message || '网络错误')
    return Promise.reject(error)
  }
)

export default api
