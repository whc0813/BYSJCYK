<template>
  <div class="max-w-5xl mx-auto px-4 py-8">
    <!-- 上传区域 -->
    <div class="bg-white rounded-2xl shadow-sm p-8 mb-8">
      <h2 class="text-xl font-semibold text-gray-800 mb-2">上传学术文献</h2>
      <p class="text-gray-500 text-sm mb-6">支持 PDF 格式，文件大小不超过 50MB</p>

      <el-upload
        class="upload-area"
        drag
        accept=".pdf"
        :show-file-list="false"
        :before-upload="handleBeforeUpload"
        :http-request="handleUpload"
      >
        <div class="py-8 text-center">
          <el-icon size="48" class="text-blue-400 mb-3"><UploadFilled /></el-icon>
          <p class="text-gray-600 mb-1">将 PDF 文件拖拽到此处，或<span class="text-blue-500 cursor-pointer">点击上传</span></p>
          <p class="text-gray-400 text-xs">仅支持 .pdf 格式</p>
        </div>
      </el-upload>

      <el-progress
        v-if="uploading"
        :percentage="uploadProgress"
        class="mt-4"
        status="striped"
        striped-flow
        :duration="10"
      />
    </div>

    <!-- 文献列表 -->
    <div class="bg-white rounded-2xl shadow-sm p-6">
      <div class="flex items-center justify-between mb-5">
        <h2 class="text-xl font-semibold text-gray-800">我的文献库</h2>
        <el-button :icon="Refresh" circle @click="loadPapers" :loading="listLoading" />
      </div>

      <el-skeleton :loading="listLoading" :rows="3" animated>
        <template #default>
          <el-empty v-if="papers.length === 0" description="暂无文献，请上传PDF文件" />
          <div v-else class="space-y-3">
            <div
              v-for="paper in papers"
              :key="paper.id"
              class="flex items-center justify-between p-4 border border-gray-100 rounded-xl hover:border-blue-200 hover:bg-blue-50 transition-all cursor-pointer group"
              @click="goToPaper(paper)"
            >
              <div class="flex items-center gap-3 flex-1 min-w-0">
                <el-icon size="20" class="text-red-400 shrink-0"><Document /></el-icon>
                <div class="min-w-0">
                  <p class="font-medium text-gray-800 truncate">{{ paper.title || paper.filename }}</p>
                  <p class="text-xs text-gray-400 mt-0.5">
                    {{ paper.authors || '作者未知' }}
                    <span v-if="paper.pub_year" class="ml-2">{{ paper.pub_year }}</span>
                    <span class="ml-2">{{ formatTime(paper.upload_time) }}</span>
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-2 ml-4 shrink-0">
                <el-tag
                  :type="statusType(paper.status)"
                  size="small"
                  round
                >{{ statusText(paper.status) }}</el-tag>
                <el-button
                  type="danger"
                  :icon="Delete"
                  circle
                  size="small"
                  text
                  class="opacity-0 group-hover:opacity-100 transition-opacity"
                  @click.stop="deletePaper(paper.id)"
                />
              </div>
            </div>
          </div>
        </template>
      </el-skeleton>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Document, Delete, Refresh } from '@element-plus/icons-vue'
import { paperApi } from '@/api/index.js'

const router = useRouter()
const papers = ref([])
const listLoading = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)

async function loadPapers() {
  listLoading.value = true
  try {
    const res = await paperApi.list()
    papers.value = res.data || []
  } finally {
    listLoading.value = false
  }
}

function handleBeforeUpload(file) {
  if (!file.name.endsWith('.pdf')) {
    ElMessage.error('仅支持PDF格式文件')
    return false
  }
  if (file.size > 50 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过50MB')
    return false
  }
  return true
}

async function handleUpload({ file }) {
  const formData = new FormData()
  formData.append('file', file)
  uploading.value = true
  uploadProgress.value = 0
  try {
    const res = await paperApi.upload(formData, (e) => {
      uploadProgress.value = Math.round((e.loaded / e.total) * 100)
    })
    ElMessage.success('上传成功，正在后台解析中...')
    await loadPapers()
    router.push(`/paper/${res.data.paper_id}`)
  } finally {
    uploading.value = false
  }
}

async function deletePaper(id) {
  await ElMessageBox.confirm('确定要删除这篇文献吗？相关对话记录也将一并删除。', '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    cancelButtonText: '取消',
  })
  await paperApi.delete(id)
  ElMessage.success('删除成功')
  await loadPapers()
}

function goToPaper(paper) {
  router.push(`/paper/${paper.id}`)
}

function statusType(status) {
  return { processing: 'warning', ready: 'success', error: 'danger' }[status] || 'info'
}

function statusText(status) {
  return { processing: '解析中', ready: '就绪', error: '失败' }[status] || status
}

function formatTime(t) {
  if (!t) return ''
  return new Date(t).toLocaleDateString('zh-CN')
}

onMounted(loadPapers)
</script>
