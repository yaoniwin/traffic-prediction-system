<template>
  <div class="page-container">
    <div class="section-title">系统配置</div>

    <div class="config-grid">
      <div class="dark-card">
        <div class="dark-card__title">高德地图配置</div>
        <el-form :model="config" label-width="120px" size="default">
          <p class="form-tip">地图凭据由部署者在本地配置，详见 README。</p>
          <el-form-item label="地图中心经度">
            <el-input v-model="config.map_center_lng" />
          </el-form-item>
          <el-form-item label="地图中心纬度">
            <el-input v-model="config.map_center_lat" />
          </el-form-item>
          <el-form-item label="默认缩放级别">
            <el-input v-model="config.map_zoom" />
          </el-form-item>
          <el-form-item label="地图主题">
            <el-select v-model="config.map_theme" style="width: 100%">
              <el-option label="暗色" value="dark" />
              <el-option label="标准" value="normal" />
              <el-option label="卫星" value="satellite" />
            </el-select>
          </el-form-item>
        </el-form>
      </div>

      <div class="dark-card">
        <div class="dark-card__title">预警阈值配置</div>
        <el-form :model="config" label-width="120px" size="default">
          <el-form-item label="黄色预警阈值">
            <el-input v-model="config.alert_yellow_threshold" />
            <div class="form-tip">高压指数 >= 此值触发黄色预警</div>
          </el-form-item>
          <el-form-item label="橙色预警阈值">
            <el-input v-model="config.alert_orange_threshold" />
            <div class="form-tip">高压指数 >= 此值触发橙色预警</div>
          </el-form-item>
          <el-form-item label="红色预警阈值">
            <el-input v-model="config.alert_red_threshold" />
            <div class="form-tip">高压指数 >= 此值触发红色预警</div>
          </el-form-item>
          <el-form-item label="TOP N 数量">
            <el-input v-model="config.top_n" />
            <div class="form-tip">排行榜默认展示数量</div>
          </el-form-item>
          <el-form-item label="刷新间隔(秒)">
            <el-input v-model="config.refresh_interval" />
          </el-form-item>
        </el-form>
      </div>
    </div>

    <div style="margin-top: 16px; text-align: center;">
      <el-button type="primary" size="large" @click="saveConfig" :loading="saving">
        保存配置
      </el-button>
      <el-button size="large" @click="loadConfig">重置</el-button>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getConfig, updateConfig } from '@/api/admin'

const config = reactive<any>({})
const saving = ref(false)

onMounted(() => loadConfig())

async function loadConfig() {
  const res: any = await getConfig()
  Object.assign(config, res)
}

async function saveConfig() {
  saving.value = true
  try {
    await updateConfig(config)
    ElMessage.success('配置已保存')
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.config-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.form-tip {
  font-size: 11px;
  color: var(--text-secondary);
  margin-top: 2px;
}

:deep(.el-form-item__label) {
  color: var(--text-secondary) !important;
}
</style>
