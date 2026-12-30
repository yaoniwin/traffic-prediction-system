<template>
  <div class="page-container">
    <div class="section-title">路径溯源</div>
    <div class="filter-bar">
      <label>路段搜索:</label>
      <el-input v-model="roadId" placeholder="输入路段ID" style="width: 160px" />
      <el-button type="primary" @click="loadTrace">查询溯源</el-button>
      <label>日期:</label>
      <el-select v-model="date" style="width: 180px">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
    </div>

    <div v-if="trace.current" class="trace-content">
      <div class="dark-card current-info">
        <div class="dark-card__title">当前路段</div>
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="路段名称">{{ trace.current.road_name }}</el-descriptions-item>
          <el-descriptions-item label="方向">{{ trace.current.direction }}</el-descriptions-item>
          <el-descriptions-item label="起点">{{ trace.current.from }}</el-descriptions-item>
          <el-descriptions-item label="终点">{{ trace.current.to }}</el-descriptions-item>
          <el-descriptions-item label="区域">{{ trace.current.district }}</el-descriptions-item>
          <el-descriptions-item label="平均速度">{{ trace.current.avg_speed }} km/h</el-descriptions-item>
          <el-descriptions-item label="总流量">{{ trace.current.total_flow }}</el-descriptions-item>
          <el-descriptions-item label="拥堵阈值">{{ trace.current.jam_speed }} km/h</el-descriptions-item>
        </el-descriptions>
      </div>

      <div class="trace-flow">
        <div class="dark-card flex-1">
          <div class="dark-card__title">上游路段 ({{ trace.upstream.length }})</div>
          <el-table :data="trace.upstream" size="small" stripe max-height="300">
            <el-table-column prop="road_name" label="路段" min-width="100" show-overflow-tooltip />
            <el-table-column prop="avg_speed" label="速度" width="70" align="center" />
            <el-table-column prop="total_flow" label="流量" width="70" align="right" />
          </el-table>
        </div>
        <div class="dark-card flex-1">
          <div class="dark-card__title">下游路段 ({{ trace.downstream.length }})</div>
          <el-table :data="trace.downstream" size="small" stripe max-height="300">
            <el-table-column prop="road_name" label="路段" min-width="100" show-overflow-tooltip />
            <el-table-column prop="avg_speed" label="速度" width="70" align="center" />
            <el-table-column prop="total_flow" label="流量" width="70" align="right" />
          </el-table>
        </div>
      </div>
    </div>

    <div v-else class="dark-card">
      <el-empty description="请输入路段ID进行溯源查询" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getRoadTrace } from '@/api/od'
import { getAvailableDates } from '@/api/dashboard'

const roadId = ref('')
const date = ref('')
const dates = ref<string[]>([])
const trace = ref<any>({})

onMounted(async () => {
  const res: any = await getAvailableDates()
  dates.value = res
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]
})

async function loadTrace() {
  if (!roadId.value) return
  const res: any = await getRoadTrace(parseInt(roadId.value), date.value)
  trace.value = res
}
</script>

<style scoped>
.trace-content { display: flex; flex-direction: column; gap: 12px; margin-top: 12px; }
.trace-flow { display: flex; gap: 12px; }
.flex-1 { flex: 1; }
</style>
