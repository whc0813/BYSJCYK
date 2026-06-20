<template>
  <el-config-provider :locale="zhCn">
    <div class="min-h-screen bg-gray-50">
      <nav class="bg-white shadow-sm border-b border-gray-200 sticky top-0 z-50">
        <div class="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <router-link to="/" class="flex items-center gap-2 text-blue-600 font-bold text-lg no-underline">
            <el-icon size="22"><Reading /></el-icon>
            <span>智能学术助手</span>
          </router-link>
          <router-link to="/" class="text-sm text-gray-500 hover:text-blue-600 transition-colors no-underline">
            文献库
          </router-link>
        </div>
      </nav>
      <router-view />
    </div>
  </el-config-provider>
</template>

<script setup>
import zhCn from 'element-plus/es/locale/lang/zh-cn'
</script>
