<!--
  智能问答对话页面 (核心功能)
  支持 SSE 流式输出 + 打字机逐字动画，仿 DeepSeek 效果
-->
<template>
  <div class="page-container">
    <div class="chat-container">
      <!-- 消息列表区域 -->
      <div class="chat-messages" ref="chatMessagesRef">
        <div v-if="messages.length === 0" class="empty-state">
          <el-icon :size="64" color="#c0c4cc"><ChatDotRound /></el-icon>
          <p style="margin-top:16px;font-size:16px">👋 欢迎使用企业内部知识库问答系统</p>
          <p style="color:var(--text-placeholder)">输入你的问题，我将从知识库中为你检索答案</p>
        </div>
        <div
          v-for="(msg, index) in messages"
          :key="index"
          :class="['message-item', msg.role]"
        >
          <div class="message-avatar">
            {{ msg.role === 'user' ? '👤' : '🤖' }}
          </div>
          <div class="message-bubble">
            <div v-if="msg.role === 'user'">{{ msg.content }}</div>
            <!-- AI 回答：流式输出时显示纯文本 + 打字机光标，完成后渲染 Markdown -->
            <div v-else-if="msg.isStreaming" class="streaming-text">
              {{ msg.content }}<span class="typing-cursor">▎</span>
            </div>
            <div v-else v-html="renderMarkdown(msg.content)" class="markdown-body" />
            <!-- 引用来源 -->
            <div v-if="msg.sources && msg.sources.length" class="sources-box">
              <p class="sources-title">📎 参考来源：</p>
              <p v-for="(s, si) in msg.sources" :key="si" class="source-item">
                {{ s.title || s.source }}
              </p>
            </div>
            <!-- 停止生成提示 -->
            <div v-if="msg.isAborted" class="abort-hint">
              ⏸️ 已停止生成
            </div>
          </div>
        </div>
        <!-- 检索中指示器 -->
        <div v-if="loading && !streamingContent" class="message-item assistant">
          <div class="message-avatar">🤖</div>
          <div class="message-bubble thinking-bubble">
            <span class="thinking-dot"></span>
            <span class="thinking-dot"></span>
            <span class="thinking-dot"></span>
            <span style="margin-left:8px;color:var(--text-secondary);font-size:13px;">正在检索知识库...</span>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input-area">
        <el-input
          v-model="question"
          type="textarea"
          :rows="2"
          placeholder="请输入你的问题，例如：公司年假政策是什么？"
          @keyup.enter.exact="handleSend"
          :disabled="loading"
          class="chat-textarea"
        />
        <!-- 发送 / 停止按钮 -->
        <el-button
          v-if="!loading"
          type="primary"
          :disabled="!question.trim()"
          @click="handleSend"
          class="action-btn"
        >
          <el-icon><Promotion /></el-icon>
        </el-button>
        <el-button
          v-else
          type="danger"
          @click="handleStop"
          class="action-btn"
        >
          <el-icon><VideoPause /></el-icon>
          <span>停止</span>
        </el-button>
        <!-- 重新生成按钮 -->
        <el-button
          v-if="lastUserQuestion && !loading"
          @click="handleRegenerate"
          class="action-btn"
        >
          <el-icon><Refresh /></el-icon>
          <span>重新生成</span>
        </el-button>
        <el-button
          :disabled="loading"
          @click="handleClear"
          class="action-btn"
        >清空</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * QAChat 智能问答对话页面
 * 通过 Fetch + ReadableStream 实现 SSE 流式输出
 * 打字机逐字动画仿 DeepSeek 效果
 */
import { ref, nextTick } from 'vue'
import { marked } from 'marked'
import { ElMessage } from 'element-plus'

/** 配置 marked */
marked.setOptions({ breaks: true, gfm: true })

/** 消息列表 */
const messages = ref([])
/** 输入框内容 */
const question = ref('')
/** 是否正在加载 */
const loading = ref(false)
/** 当前流式输出内容（共享引用，指向 messages 中最后一个 assistant 消息的 content） */
const streamingContent = ref('')
/** 上一次用户问题（用于重新生成） */
const lastUserQuestion = ref('')
/** 聊天区域 DOM 引用 */
const chatMessagesRef = ref(null)
/** AbortController 引用 */
let abortController = null
/** 超时定时器 */
let streamTimeout = null

/**
 * 渲染 Markdown 为 HTML
 */
function renderMarkdown(text) {
  if (!text) return ''
  try {
    return marked.parse(text)
  } catch {
    return text.replace(/</g, '<').replace(/\n/g, '<br>')
  }
}

/**
 * 节流滚动到底部（避免流式输出时频繁滚动带来的性能抖动）
 */
let scrollPending = false
function scrollToBottomThrottled() {
  if (scrollPending) return
  scrollPending = true
  requestAnimationFrame(() => {
    if (chatMessagesRef.value) {
      chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
    }
    scrollPending = false
  })
}

/**
 * 立即滚动到底部（切换消息时使用）
 */
async function scrollToBottom() {
  await nextTick()
  if (chatMessagesRef.value) {
    chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
  }
}

/**
 * 发送问题 - 使用 Fetch ReadableStream 接收 SSE 流式数据
 */
async function handleSend() {
  const q = question.value.trim()
  if (!q || loading.value) return

  loading.value = true
  lastUserQuestion.value = q
  streamingContent.value = ''

  // 添加用户消息
  messages.value.push({ role: 'user', content: q })
  question.value = ''
  await scrollToBottom()

  // 创建 AI 回复占位（流式输出使用纯文本，完成后再渲染 Markdown）
  const aiMsg = { role: 'assistant', content: '', isStreaming: true, sources: [], isAborted: false }
  messages.value.push(aiMsg)
  // streamingContent 指向同一个 content 字符串引用
  streamingContent.value = aiMsg.content
  await scrollToBottom()

  // 发起 SSE 请求
  await streamQuestion(q, aiMsg)
}

/**
 * 重新生成：移除最后一条 AI 回复，重新发起相同问题
 */
async function handleRegenerate() {
  if (loading.value || !lastUserQuestion.value) return
  loading.value = true
  streamingContent.value = ''

  // 移除上一条 AI 回复
  const lastMsg = messages.value[messages.value.length - 1]
  if (lastMsg && lastMsg.role === 'assistant') {
    messages.value.pop()
  }

  // 创建新的 AI 回复占位
  const aiMsg = { role: 'assistant', content: '', isStreaming: true, sources: [], isAborted: false }
  messages.value.push(aiMsg)
  streamingContent.value = aiMsg.content
  await scrollToBottom()

  await streamQuestion(lastUserQuestion.value, aiMsg)
}

/**
 * 停止生成
 */
function handleStop() {
  if (abortController) {
    abortController.abort()
    abortController = null
  }
  if (streamTimeout) {
    clearTimeout(streamTimeout)
    streamTimeout = null
  }
  // 标记最后一条 AI 消息为已停止
  const lastMsg = messages.value[messages.value.length - 1]
  if (lastMsg && lastMsg.role === 'assistant') {
    lastMsg.isStreaming = false
    lastMsg.isAborted = true
    if (!lastMsg.content) {
      lastMsg.content = '（已停止生成）'
    }
  }
  loading.value = false
  streamingContent.value = ''
}

/**
 * 核心：SSE 流式请求
 * @param {string} q - 用户问题
 * @param {object} aiMsg - AI 消息对象（响应式）
 */
async function streamQuestion(q, aiMsg) {
  const token = localStorage.getItem('token')
  abortController = new AbortController()
  streamTimeout = setTimeout(() => abortController.abort(), 120000) // 2 分钟超时

  try {
    const response = await fetch('/api/qa/ask', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ question: q }),
      signal: abortController.signal
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      throw new Error(errorData.message || '请求失败: ' + response.status)
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = ''

      for (let i = 0; i < lines.length; i++) {
        const line = lines[i].trim()
        if (!line) continue
        if (!line.startsWith('data: ')) continue

        // 最后一行可能不完整，放回 buffer
        if (i === lines.length - 1 && !line.endsWith('}')) {
          buffer = line
          continue
        }

        try {
          const jsonStr = line.substring(6) // 去掉 "data: " 前缀
          const data = JSON.parse(jsonStr)

          if (data.type === 'content' || data.type === 'token') {
            // 逐字追加内容
            aiMsg.content += data.data || data.content || ''
            scrollToBottomThrottled()
          } else if (data.type === 'session') {
            // 记录会话 ID（可用于后续对话上下文）
          } else if (data.type === 'sources') {
            aiMsg.sources = data.sources || []
          } else if (data.type === 'done') {
            aiMsg.isStreaming = false
          } else if (data.type === 'error') {
            aiMsg.content += '\n\n❌ ' + (data.message || '生成出错')
            aiMsg.isStreaming = false
          }
        } catch (e) {
          // JSON 不完整或解析失败，忽略该行
        }
      }
    }
  } catch (error) {
    if (error.name === 'AbortError') {
      // 用户手动停止 → 已在 handleStop 中处理
      if (aiMsg.isStreaming) {
        aiMsg.isStreaming = false
        aiMsg.isAborted = true
        if (!aiMsg.content) aiMsg.content = '（已停止生成）'
      }
    } else {
      aiMsg.content += '\n\n❌ ' + (error.message || '网络错误')
      aiMsg.isStreaming = false
      ElMessage.error(error.message || '网络错误')
    }
  } finally {
    clearTimeout(streamTimeout)
    streamTimeout = null
    abortController = null
    loading.value = false
    streamingContent.value = ''
    aiMsg.isStreaming = false
    await scrollToBottom()
  }
}

/** 清空聊天记录 */
function handleClear() {
  messages.value = []
  lastUserQuestion.value = ''
}
</script>

<style scoped>
/* ========== 打字机光标闪烁 ========== */
.typing-cursor {
  display: inline;
  color: var(--primary-color);
  font-weight: 700;
  animation: cursorBlink 1s step-end infinite;
}

@keyframes cursorBlink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

/* ========== 流式文本区域 ========== */
.streaming-text {
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.8;
  min-height: 1.5em;
}

/* ========== Markdown 渲染后内容 ========== */
.markdown-body :deep(pre) {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 14px 18px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 10px 0;
  font-size: 13px;
  line-height: 1.6;
}

.markdown-body :deep(code) {
  font-family: 'SF Mono', 'Fira Code', 'Courier New', monospace;
  font-size: 13px;
}

.markdown-body :deep(p code) {
  background: rgba(64, 158, 255, 0.1);
  color: var(--primary-dark);
  padding: 2px 6px;
  border-radius: 4px;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  padding-left: 20px;
  margin: 8px 0;
}

.markdown-body :deep(li) {
  margin: 4px 0;
  line-height: 1.7;
}

.markdown-body :deep(table) {
  border-collapse: collapse;
  margin: 10px 0;
  width: 100%;
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  border: 1px solid var(--border-color);
  padding: 8px 12px;
  text-align: left;
}

.markdown-body :deep(th) {
  background: #f5f7fa;
  font-weight: 600;
}

.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--primary-color);
  padding: 4px 12px;
  margin: 10px 0;
  color: var(--text-secondary);
  background: rgba(64, 158, 255, 0.05);
  border-radius: 0 6px 6px 0;
}

/* ========== 思考中动画 ========== */
.thinking-bubble {
  display: flex;
  align-items: center;
  gap: 6px;
}

.thinking-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--primary-color);
  animation: dotPulse 1.4s ease-in-out infinite both;
}

.thinking-dot:nth-child(1) { animation-delay: 0s; }
.thinking-dot:nth-child(2) { animation-delay: 0.2s; }
.thinking-dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes dotPulse {
  0%, 80%, 100% { opacity: 0.3; transform: scale(0.8); }
  40% { opacity: 1; transform: scale(1.2); }
}

/* ========== 停止生成提示 ========== */
.abort-hint {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-secondary);
  font-style: italic;
}

/* ========== 引用来源区域 ========== */
.sources-box {
  margin-top: 12px;
  padding: 10px 14px;
  background: #e8f4fd;
  border-radius: 8px;
  font-size: 12px;
}

.sources-title {
  font-weight: 600;
  color: var(--primary-color);
  margin-bottom: 4px;
}

.source-item {
  color: var(--text-regular);
  line-height: 1.6;
}

/* ========== 输入区域优化 ========== */
.chat-input-area {
  display: flex;
  gap: 8px;
  align-items: flex-end;
  flex-wrap: wrap;
}

.chat-textarea {
  flex: 1;
  min-width: 200px;
}

.action-btn {
  height: 40px;
  align-self: flex-end;
  white-space: nowrap;
}

.action-btn .el-icon + span {
  margin-left: 4px;
}
</style>
