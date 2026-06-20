<template>
  <div class="p-4">
    <div class="flex items-center justify-between mb-5">
      <h3 class="font-semibold text-gray-700">相关文献推荐</h3>
      <div class="flex gap-2">
        <el-button size="small" plain @click="clearAndRegenerate" :disabled="loading">重新生成</el-button>
        <el-button type="primary" size="small" :loading="loading" @click="loadRecommendations" round>
          {{ recommendations.length ? '刷新' : '获取推荐' }}
        </el-button>
      </div>
    </div>

    <el-skeleton :loading="loading" :rows="4" animated>
      <template #default>
        <el-empty v-if="recommendations.length === 0" description="点击「获取推荐」，系统将基于知网为您推荐相关文献" />
        <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div
            v-for="rec in recommendations"
            :key="rec.id"
            class="border border-gray-100 rounded-xl p-4 hover:shadow-md hover:border-blue-200 transition-all bg-white"
          >
            <div class="flex items-start justify-between gap-2 mb-2">
              <h4 class="font-medium text-gray-900 text-sm leading-snug flex-1">{{ rec.rec_title }}</h4>
              <a
                v-if="rec.rec_url"
                :href="rec.rec_url"
                target="_blank"
                class="shrink-0"
              >
                <el-button type="primary" size="small" plain round :icon="Link">知网</el-button>
              </a>
            </div>
            <div class="text-xs text-gray-400 mb-2 space-x-2">
              <span v-if="rec.rec_authors">{{ rec.rec_authors }}</span>
              <span v-if="rec.rec_year">{{ rec.rec_year }}</span>
              <span v-if="rec.rec_source" class="text-blue-400">{{ rec.rec_source }}</span>
            </div>
            <div class="bg-amber-50 rounded-lg px-3 py-2">
              <p class="text-xs text-amber-700 font-semibold mb-1">推荐理由</p>
              <p class="text-xs text-gray-600 leading-5">{{ rec.reason }}</p>
            </div>
          </div>
        </div>
      </template>
    </el-skeleton>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Link } from '@element-plus/icons-vue'
import { recApi } from '@/api/index.js'

const props = defineProps({ paperId: Number })
const recommendations = ref([])
const loading = ref(false)

async function loadRecommendations() {
  loading.value = true
  try {
    const res = await recApi.generate(props.paperId)
    recommendations.value = res.data || []
    if (recommendations.value.length === 0) {
      ElMessage.warning('未找到相关推荐文献')
    }
  } catch (e) {
    ElMessage.error('获取推荐失败')
  } finally {
    loading.value = false
  }
}

async function clearAndRegenerate() {
  await recApi.clear(props.paperId)
  recommendations.value = []
  await loadRecommendations()
}

onMounted(async () => {
  // 先尝试加载已有推荐
  try {
    const res = await recApi.get(props.paperId)
    recommendations.value = res.data || []
  } catch {}
})
</script>
