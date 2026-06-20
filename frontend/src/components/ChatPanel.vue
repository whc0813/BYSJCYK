<template>
  <div class="flex h-full gap-4 p-4">
    <!-- 左侧会话列表 -->
    <div class="w-48 shrink-0 flex flex-col gap-2">
      <el-button type="primary" plain round size="small" @click="createSession" class="w-full">
        <el-icon><Plus /></el-icon> 新建对话
      </el-button>
      <div class="flex-1 overflow-y-auto space-y-1">
        <div
          v-for="s in sessions"
          :key="s.session_id"
          class="px-3 py-2 rounded-lg text-sm cursor-pointer truncate transition-colors group flex items-center justify-between"
          :class="currentSessionId === s.session_id ? 'bg-blue-100 text-blue-700' : 'hover:bg-gray-100 text-gray-600'"
          @click="loadSession(s.session_id)"
        >
          <span class="truncate">{{ s.session_name }}</span>
          <el-icon
            class="shrink-0 ml-1 opacity-0 group-hover:opacity-100 hover:text-red-500"
            @click.stop="deleteSession(s.session_id)"
          ><Delete /></el-icon>
        </div>
      </div>
    </div>

    <!-- 右侧聊天区 -->
    <div class="flex-1 flex flex-col bg-gray-50 rounded-xl overflow-hidden">
      <!-- 消息列表 -->
      <div ref="msgListRef" class="flex-1 overflow-y-auto p-4 space-y-4">
        <el-empty v-if="messages.length === 0" description="选择或新建对话，向文献提问" class="mt-16" />
        <div v-for="(msg, i) in messages" :key="i" class="flex" :class="msg.role === 'user' ? 'justify-end' : 'justify-start'">
          <div
            class="max-w-[80%] px-4 py-2.5 rounded-2xl text-sm leading-6 whitespace-pre-wrap"
            :class="msg.role === 'user'
              ? 'bg-blue-500 text-white rounded-br-sm'
              : 'bg-white text-gray-800 shadow-sm rounded-bl-sm'"
          >{{ msg.content }}</div>
        </div>
        <!-- 流式AI回复 -->
        <div v-if="streaming" class="flex justify-start">
          <div class="max-w-[80%] px-4 py-2.5 rounded-2xl rounded-bl-sm bg-white text-gray-800 shadow-sm text-sm leading-6 whitespace-pre-wrap">
            {{ streamingText }}<span class="inline-block w-0.5 h-4 bg-blue-500 animate-pulse ml-0.5 align-middle" />
          </div>
        </div>
      </div>

      <!-- 输入框 -->
      <div class="p-3 bg-white border-t border-gray-100">
        <!-- 快捷提问 -->
        <div class="flex flex-wrap gap-1.5 mb-2">
          <el-tag
            v-for="q in quickQuestions"
            :key="q"
            size="small"
            round
            class="cursor-pointer hover:bg-blue-100 hover:border-blue-400 select-none"
            @click="quickAsk(q)"
          >{{ q }}</el-tag>
        </div>
        <div class="flex gap-2">
          <el-input
            v-model="inputText"
            class="chat-input"
            type="textarea"
            :autosize="{ minRows: 1, maxRows: 3 }"
            placeholder="输入问题，按 Ctrl+Enter 发送..."
            @keydown.ctrl.enter="sendMessage"
            resize="none"
          />
          <el-button
            type="primary"
            :icon="Promotion"
            :loading="streaming"
            @click="sendMessage"
            class="self-end"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus, Delete, Promotion } from '@element-plus/icons-vue'
import { chatApi } from '@/api/index.js'

const props = defineProps({ paperId: Number })

const quickQuestions = [
  '总结本文的核心贡献',
  '解释文中的研究方法',
  '文中有哪些关键术语？',
  '实验结果如何？',
  '本文的创新点是什么？',
  '文中存在哪些局限性？',
]

function quickAsk(q) {
  inputText.value = q
  sendMessage()
}

const sessions = ref([])
const currentSessionId = ref(null)
const messages = ref([])
const inputText = ref('')
const streaming = ref(false)
const streamingText = ref('')
const msgListRef = ref(null)

async function loadSessions() {
  const res = await chatApi.getSessions(props.paperId)
  sessions.value = res.data || []
}

async function createSession() {
  const res = await chatApi.createSession(props.paperId, '新对话')
  sessions.value.unshift(res.data)
  await loadSession(res.data.session_id)
}

async function loadSession(sessionId) {
  currentSessionId.value = sessionId
  const res = await chatApi.getHistory(sessionId)
  messages.value = res.data || []
  scrollToBottom()
}

async function deleteSession(sessionId) {
  await chatApi.deleteSession(sessionId)
  sessions.value = sessions.value.filter(s => s.session_id !== sessionId)
  if (currentSessionId.value === sessionId) {
    currentSessionId.value = null
    messages.value = []
  }
}

async function sendMessage() {
  const question = inputText.value.trim()
  if (!question) return
  if (!currentSessionId.value) {
    const res = await chatApi.createSession(props.paperId, question.slice(0, 15))
    sessions.value.unshift(res.data)
    currentSessionId.value = res.data.session_id
  }

  messages.value.push({ role: 'user', content: question })
  inputText.value = ''
  streaming.value = true
  streamingText.value = ''
  scrollToBottom()

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        paper_id: props.paperId,
        session_id: currentSessionId.value,
        question,
      }),
    })

    const reader = response.body.getReader()
    const decoder = new TextDecoder()

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      const text = decoder.decode(value)
      const lines = text.split('\n').filter(l => l.startsWith('data:'))
      for (const line of lines) {
        try {
          const data = JSON.parse(line.slice(5).trim())
          if (data.type === 'chunk') {
            streamingText.value += data.content
            scrollToBottom()
          }
          if (data.type === 'done') {
            messages.value.push({ role: 'assistant', content: streamingText.value })
            streamingText.value = ''
            streaming.value = false
          }
          if (data.type === 'error') {
            ElMessage.error(data.message)
            streaming.value = false
          }
        } catch {}
      }
    }
  } catch (e) {
    ElMessage.error('发送失败: ' + e.message)
    streaming.value = false
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (msgListRef.value) {
      msgListRef.value.scrollTop = msgListRef.value.scrollHeight
    }
  })
}

function fillQuestion(text) {
  inputText.value = text
  nextTick(() => {
    const el = document.querySelector('.chat-input textarea')
    if (el) el.focus()
  })
}

defineExpose({ fillQuestion })

onMounted(loadSessions)
</script>
