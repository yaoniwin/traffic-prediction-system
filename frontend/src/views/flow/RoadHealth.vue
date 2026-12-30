<template>
  <div class="page-container">
    <div class="section-title">路段健康分析</div>
    <div class="filter-bar">
      <label>日期:</label>
      <el-select v-model="date" style="width: 180px" @change="loadData">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
      <label>区域:</label>
      <el-select v-model="district" clearable placeholder="全部区域" style="width: 150px" @change="loadData">
        <el-option v-for="d in districts" :key="d" :label="d" :value="d" />
      </el-select>
      <label>道路类型:</label>
      <el-select v-model="roadType" clearable placeholder="全部类型" style="width: 130px" @change="loadData">
        <el-option label="高速公路" :value="1" />
        <el-option label="主干道" :value="2" />
        <el-option label="次干道" :value="3" />
        <el-option label="支路" :value="4" />
      </el-select>
    </div>
    <div class="health-content">
      <div class="dark-card summary-card">
        <div class="dark-card__title">路段状态分布</div>
        <div class="chart-box" ref="pieChartRef"></div>
      </div>
      <div class="dark-card table-card">
        <div class="dark-card__title">最拥堵路段 TOP 20</div>
        <el-table :data="data.most_congested" size="small" stripe max-height="500">
          <el-table-column prop="road_name" label="路段名称" min-width="100" show-overflow-tooltip />
          <el-table-column prop="district" label="区域" width="80" />
          <el-table-column prop="road_type" label="类型" width="75" />
          <el-table-column prop="avg_speed" label="速度(km/h)" width="95" align="center">
            <template #default="{ row }">
              <span :class="row.avg_speed < row.jam_speed ? 'alert-red' : 'alert-green'">{{ row.avg_speed }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="total_flow" label="总流量" width="80" align="right" />
          <el-table-column prop="status" label="状态" width="80" align="center">
            <template #default="{ row }">
              <span class="status-badge" :class="statusClass(row.status)">{{ row.status }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getRoadHealth } from '@/api/flow'
import { getAvailableDates } from '@/api/dashboard'
import { getDistricts } from '@/api/admin'

const date = ref('')
const dates = ref<string[]>([])
const district = ref('')
const districts = ref<string[]>([])
const roadType = ref<number | undefined>(undefined)
const data = ref<any>({})
const pieChartRef = ref<HTMLElement>()
let pieChart: echarts.ECharts | null = null

function statusClass(status: string) {
  const m: any = { '畅通': 'smooth', '缓行': 'slow', '拥堵': 'congested', '严重拥堵': 'serious' }
  return m[status] || ''
}

onMounted(async () => {
  const [dRes, distRes]: any[] = await Promise.all([getAvailableDates(), getDistricts()])
  dates.value = dRes
  districts.value = distRes
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]
  await nextTick()
  pieChart = echarts.init(pieChartRef.value!)
  loadData()
  window.addEventListener('resize', () => pieChart?.resize())
})

async function loadData() {
  const res: any = await getRoadHealth(date.value, district.value || undefined, roadType.value)
  data.value = res
  renderPieChart(res.summary)
}

function renderPieChart(summary: any) {
  if (!summary) return
  pieChart?.setOption({
    tooltip: { trigger: 'item' },
    legend: {
      orient: 'horizontal',
      left: 'center',
      bottom: 0,
      textStyle: { color: '#8BA3C7' },
    },
    series: [{
      type: 'pie',
      center: ['50%', '44%'],
      radius: ['30%', '44%'],
      data: [
        { value: summary.smooth, name: '畅通', itemStyle: { color: '#52C41A' } },
        { value: summary.slow, name: '缓行', itemStyle: { color: '#FADB14' } },
        { value: summary.congested, name: '拥堵', itemStyle: { color: '#FA8C16' } },
        { value: summary.serious, name: '严重拥堵', itemStyle: { color: '#F5222D' } },
      ],
      label: { color: '#8BA3C7' },
    }],
  })
}
</script>

<style scoped>
.health-content { display: flex; gap: 12px; margin-top: 12px; }
.summary-card { width: 300px; }
.table-card { flex: 1; }
.chart-box { height: 300px; }
</style>
