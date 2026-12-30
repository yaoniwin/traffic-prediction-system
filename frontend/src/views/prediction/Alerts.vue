<template>
  <div class="page-container">
    <div class="section-title">预测预警清单</div>
    <div class="filter-bar">
      <label>日期:</label>
      <el-select v-model="date" style="width: 180px" @change="loadData">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
      <label>预警等级:</label>
      <el-select v-model="level" clearable placeholder="全部" style="width: 120px" @change="loadData">
        <el-option label="红色预警" value="red" />
        <el-option label="橙色预警" value="orange" />
        <el-option label="黄色预警" value="yellow" />
      </el-select>
      <label>区域:</label>
      <el-select v-model="district" clearable placeholder="全部区域" style="width: 130px" @change="loadData">
        <el-option v-for="d in districts" :key="d" :label="d" :value="d" />
      </el-select>
    </div>
    <div class="dark-card">
      <el-table :data="alerts" size="small" stripe max-height="500">
        <el-table-column prop="road_name" label="路段名称" min-width="100" show-overflow-tooltip />
        <el-table-column prop="direction" label="方向" width="65" />
        <el-table-column prop="district" label="区域" width="75" />
        <el-table-column prop="jam_speed" label="阈值(km/h)" width="90" align="center" />
        <el-table-column prop="predicted_min_speed" label="预测最低速度" width="110" align="center">
          <template #default="{ row }">
            <span class="alert-red">{{ row.predicted_min_speed }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="pressure_index" label="高压指数" width="80" align="center">
          <template #default="{ row }">
            <span :class="'alert-' + row.level">{{ row.pressure_index }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="level_text" label="预警等级" width="90" align="center">
          <template #default="{ row }">
            <span class="status-badge" :class="row.level === 'red' ? 'serious' : row.level === 'orange' ? 'congested' : 'slow'">
              {{ row.level_text }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="suggestion" label="建议措施" min-width="200" show-overflow-tooltip />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getPredictionAlerts } from '@/api/prediction'
import { getAvailableDates } from '@/api/dashboard'
import { getDistricts } from '@/api/admin'

const date = ref('')
const dates = ref<string[]>([])
const level = ref('')
const district = ref('')
const districts = ref<string[]>([])
const alerts = ref<any[]>([])

onMounted(async () => {
  const [dRes, distRes]: any[] = await Promise.all([getAvailableDates(), getDistricts()])
  dates.value = dRes
  districts.value = distRes
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]
  loadData()
})

async function loadData() {
  const res: any = await getPredictionAlerts(date.value, level.value || undefined, district.value || undefined)
  alerts.value = res
}
</script>
