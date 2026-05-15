<!--
  用户登录页面
  支持管理员和普通用户登录
-->
<template>
  <div class="auth-container">
    <div class="auth-card">
      <h1>企业内部知识库</h1>
      <p class="subtitle">问答Agent系统 - 登录</p>
      <el-form ref="formRef" :model="form" :rules="rules" size="large">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" prefix-icon="User" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" placeholder="请输入密码" prefix-icon="Lock" show-password @keyup.enter="handleLogin" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" style="width:100%" @click="handleLogin">
            登 录
          </el-button>
        </el-form-item>
      </el-form>
      <div class="auth-footer">
        还没有账号？<router-link to="/register">立即注册</router-link>
      </div>
      <div class="demo-tips">
        <p>测试账号：admin / 123456（管理员）</p>
        <p>测试账号：zhangsan / 123456（普通用户）</p>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * Login 登录页面
 * 调用后端 /api/auth/login 接口完成认证
 */
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref(null)
const loading = ref(false)

const form = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

/** 处理登录 */
async function handleLogin() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const res = await userStore.login(form.username, form.password)
    if (res.code === 200) {
      ElMessage.success('登录成功！')
      // 根据角色跳转不同页面
      if (userStore.isAdmin) {
        router.push('/admin/dashboard')
      } else {
        router.push('/chat')
      }
    }
  } catch (e) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-footer {
  text-align: center;
  color: var(--text-secondary);
  font-size: 13px;
}
.auth-footer a {
  color: var(--primary-color);
  text-decoration: none;
}
.demo-tips {
  margin-top: 20px;
  padding: 12px;
  background: #f0f9ff;
  border-radius: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.8;
}
</style>
