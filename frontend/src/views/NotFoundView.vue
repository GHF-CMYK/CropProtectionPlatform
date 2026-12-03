<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <div class="not-found">
    <el-result icon="warning" title="页面不存在" sub-title="请检查地址，或返回识别工作区。">
      <template #extra>
        <el-button type="primary" @click="router.replace('/recognize')">返回工作台</el-button>
      </template>
    </el-result>
  </div>
</template>

<style scoped>
.not-found {
  min-height: 60vh;
  display: grid;
  place-items: center;
}
</style>
