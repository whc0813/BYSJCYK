<template>
  <div class="max-w-7xl mx-auto px-4 py-6">
    <!-- 顶部文献信息 -->
    <div v-if="paper" class="bg-white rounded-2xl shadow-sm p-6 mb-5">
      <div class="flex items-start justify-between gap-4">
        <div>
          <el-tag :type="statusType(paper.status)" size="small" round class="mb-2">
            {{ statusText(paper.status) }}
          </el-tag>
          <h1 class="text-2xl font-bold text-gray-900 mb-1">{{ paper.title || paper.filename }}</h1>
          <p class="text-gray-500 text-sm">
            <span v-if="paper.authors">{{ paper.authors }}</span>
            <span v-if="paper.pub_year" class="ml-3">{{ paper.pub_year }}</span>
            <span v-if="paper.journal" class="ml-3">{{ paper.journal }}</span>
          </p>
          <div v-if="paper.keywords" class="mt-2 flex flex-wrap gap-1">
            <el-tag
              v-for="kw in paper.keywords.split(',')"
              :key="kw"
              size="small"
              type="info"
              round
            >{{ kw.trim() }}</el-tag>
          </div>
        </div>
        <div class="flex gap-2">
          <el-button :loading="reparsing" size="small" plain round @click="reparseDoc">重新解析</el-button>
          <el-button :icon="ArrowLeft" @click="$router.push('/')" plain round>返回</el-button>
        </div>
      </div>
    </div>

    <el-skeleton v-else :rows="3" animated class="bg-white rounded-2xl p-6 mb-5" />

    <!-- 处理中提示 -->
    <el-alert
      v-if="paper && paper.status === 'processing'"
      title="文献正在后台解析中，请稍后刷新页面..."
      type="warning"
      show-icon
      :closable="false"
      class="mb-5"
    />

    <!-- 主体：三栏Tab -->
    <el-tabs v-if="paper && paper.status === 'ready'" v-model="activeTab" type="border-card" class="rounded-2xl">
      <!-- Tab1: 摘要 -->
      <el-tab-pane label="智能摘要" name="summary">
        <div class="p-4">
          <div class="flex items-center justify-between mb-4">
            <h3 class="font-semibold text-gray-700">文献摘要</h3>
            <el-button type="primary" :loading="summaryLoading" @click="generateSummary" round size="small">
              {{ summaryText ? '重新生成' : '生成摘要' }}
            </el-button>
          </div>

          <div v-if="summaryLoading" class="bg-blue-50 rounded-xl p-5 min-h-32">
            <div class="text-gray-700 leading-8 summary-content" v-html="renderSummary(summaryText)"></div>
            <span class="inline-block w-0.5 h-4 bg-blue-500 animate-pulse ml-0.5 align-middle" />
          </div>
          <div v-else-if="summaryText" class="bg-gray-50 rounded-xl p-5">
            <div class="text-gray-700 leading-8 summary-content" v-html="renderSummary(summaryText)"></div>
          </div>
          <el-empty v-else description="点击「生成摘要」按钮开始分析" />

          <!-- 元数据卡片 -->
          <div v-if="paper" class="mt-6 grid grid-cols-1 md:grid-cols-2 gap-4">
            <div v-if="paper.research_method" class="bg-amber-50 rounded-xl p-4">
              <p class="text-xs text-amber-600 font-semibold mb-1">研究方法</p>
              <p class="text-sm text-gray-700">{{ paper.research_method }}</p>
            </div>
            <div v-if="paper.conclusion" class="bg-green-50 rounded-xl p-4">
              <p class="text-xs text-green-600 font-semibold mb-1">核心结论</p>
              <p class="text-sm text-gray-700">{{ paper.conclusion }}</p>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <!-- Tab2: 问答 -->
      <el-tab-pane label="智能问答" name="chat">
        <div class="flex h-[680px] gap-0">
          <!-- 左侧：原文展示 -->
          <div class="w-[45%] border-r border-gray-100 flex flex-col">
            <div class="px-4 pt-3 pb-2 flex items-center justify-between border-b border-gray-100 bg-white">
              <span class="text-sm font-semibold text-gray-600">文献原文</span>
              <span class="text-xs text-gray-400">选中文字后可直接提问</span>
            </div>
            <div
              ref="rawTextRef"
              class="flex-1 overflow-y-auto px-5 py-4 text-sm text-gray-700 leading-7 whitespace-pre-wrap select-text cursor-text font-[system-ui]"
              @mouseup="onTextSelect"
            >
              <el-skeleton v-if="rawTextLoading" :rows="20" animated />
              <span v-else-if="!rawText" class="text-gray-400">原文加载中...</span>
              <template v-else>{{ rawText }}</template>
            </div>
          </div>
          <!-- 选中文字浮动提问按钮 -->
          <div
            v-if="selectionPopup.visible"
            class="fixed z-50 bg-blue-600 text-white text-xs rounded-lg px-3 py-1.5 shadow-lg cursor-pointer hover:bg-blue-700 flex items-center gap-1"
            :style="{ left: selectionPopup.x + 'px', top: selectionPopup.y + 'px' }"
            @mousedown.prevent="askAboutSelection"
          >
            <el-icon><ChatDotRound /></el-icon> 针对选中内容提问
          </div>
          <!-- 右侧：聊天 -->
          <div class="flex-1">
            <ChatPanel ref="chatPanelRef" :paper-id="paperId" />
          </div>
        </div>
      </el-tab-pane>

      <!-- Tab3: 推荐 -->
      <el-tab-pane label="相关推荐" name="rec">
        <RecommendPanel :paper-id="paperId" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft, ChatDotRound } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { paperApi, summaryApi } from '@/api/index.js'
import ChatPanel from '@/components/ChatPanel.vue'
import RecommendPanel from '@/components/RecommendPanel.vue'

const route = useRoute()
const paperId = Number(route.params.id)
const paper = ref(null)
const activeTab = ref('summary')
const summaryText = ref('')
const summaryLoading = ref(false)
const reparsing = ref(false)
const rawText = ref('')
const rawTextLoading = ref(false)
const rawTextRef = ref(null)
const chatPanelRef = ref(null)
const selectionPopup = ref({ visible: false, x: 0, y: 0, text: '' })
let pollTimer = null

async function loadPaper() {
  const res = await paperApi.getStatus(paperId)
  paper.value = res.data
  if (paper.value.status === 'processing') {
    pollTimer = setTimeout(loadPaper, 3000)
  } else {
    clearTimeout(pollTimer)
    // 尝试加载已有摘要
    try {
      const sRes = await summaryApi.get(paperId)
      summaryText.value = sRes.data.summary
    } catch {}
  }
}

async function generateSummary() {
  const isRegen = !!summaryText.value
  summaryLoading.value = true
  summaryText.value = ''
  try {
    const url = isRegen ? `/api/summary/${paperId}?force=true` : `/api/summary/${paperId}`
    const response = await fetch(url, { method: 'POST' })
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
          if (data.type === 'chunk') summaryText.value += data.content
          if (data.type === 'done') summaryLoading.value = false
          if (data.type === 'error') {
            ElMessage.error(data.message)
            summaryLoading.value = false
          }
        } catch {}
      }
    }
  } catch (e) {
    ElMessage.error('生成摘要失败: ' + e.message)
  } finally {
    summaryLoading.value = false
  }
}

async function reparseDoc() {
  reparsing.value = true
  try {
    await paperApi.reparse(paperId)
    ElMessage.success('已开始重新解析，请稍候...')
    paper.value = { ...paper.value, status: 'processing' }
    pollTimer = setTimeout(loadPaper, 3000)
  } catch (e) {
    ElMessage.error('重新解析失败')
  } finally {
    reparsing.value = false
  }
}

function renderSummary(text) {
  if (!text) return ''
  // 将 **标题：** 转为带颜色的段落标题
  let html = text
    .replace(/\*\*(.+?)：\*\*/g, '<strong class="summary-section-title">$1：</strong>')
    .replace(/\n/g, '<br>')
  return html
}

function statusType(s) {
  return { processing: 'warning', ready: 'success', error: 'danger' }[s] || 'info'
}
function statusText(s) {
  return { processing: '解析中', ready: '就绪', error: '解析失败' }[s] || s
}

async function loadRawText() {
  if (rawText.value) return
  rawTextLoading.value = true
  try {
    const res = await paperApi.getRawText(paperId)
    rawText.value = res.data.raw_text
  } catch {}
  finally { rawTextLoading.value = false }
}

function onTextSelect() {
  const sel = window.getSelection()
  const text = sel ? sel.toString().trim() : ''
  if (!text || text.length < 5) {
    selectionPopup.value.visible = false
    return
  }
  const range = sel.getRangeAt(0)
  const rect = range.getBoundingClientRect()
  selectionPopup.value = {
    visible: true,
    x: rect.left + rect.width / 2 - 80,
    y: rect.top - 40 + window.scrollY,
    text,
  }
}

function askAboutSelection() {
  const selected = selectionPopup.value.text
  selectionPopup.value.visible = false
  window.getSelection()?.removeAllRanges()
  if (chatPanelRef.value && selected) {
    chatPanelRef.value.fillQuestion(`请解释以下文献内容：\n「${selected}」`)
  }
}

document.addEventListener('mousedown', (e) => {
  if (!rawTextRef.value?.contains(e.target)) {
    selectionPopup.value.visible = false
  }
})

watch(activeTab, (tab) => {
  if (tab === 'chat') loadRawText()
})

onMounted(loadPaper)
</script>

<style scoped>
.summary-content :deep(.summary-section-title) {
  display: block;
  margin-top: 1rem;
  margin-bottom: 0.25rem;
  font-size: 0.95rem;
  font-weight: 700;
  color: #1d4ed8;
}
.summary-content :deep(br + br) {
  display: none;
}
</style>
