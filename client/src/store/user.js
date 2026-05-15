/**
 * 用户状态管理 (Pinia Store)
 * 管理用户登录状态、令牌、用户信息等
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api'

export const useUserStore = defineStore('user', () => {
  /** 当前用户信息 */
  const userInfo = ref(null)
  /** JWT 令牌 */
  const token = ref(localStorage.getItem('token') || '')

  /** 是否已登录 */
  const isLoggedIn = computed(() => !!token.value)
  /** 用户角色 */
  const role = computed(() => userInfo.value?.role || '')
  /** 是否是管理员 */
  const isAdmin = computed(() => role.value === 'admin')

  /** 登录 */
  async function login(username, password) {
    const res = await api.post('/auth/login', { username, password })
    if (res.code === 200) {
      token.value = res.data.token
      userInfo.value = res.data.user
      localStorage.setItem('token', res.data.token)
      localStorage.setItem('userInfo', JSON.stringify(res.data.user))
    }
    return res
  }

  /** 获取用户信息 */
  async function fetchUserInfo() {
    const res = await api.get('/auth/userinfo')
    if (res.code === 200) {
      userInfo.value = res.data
      localStorage.setItem('userInfo', JSON.stringify(res.data))
    }
    return res
  }

  /** 从 localStorage 恢复用户状态 */
  function restoreUser() {
    const stored = localStorage.getItem('userInfo')
    if (stored) {
      try { userInfo.value = JSON.parse(stored) } catch (e) { /* ignore */ }
    }
  }

  /** 退出登录 */
  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.clear()
  }

  return { userInfo, token, isLoggedIn, role, isAdmin, login, fetchUserInfo, restoreUser, logout }
})
