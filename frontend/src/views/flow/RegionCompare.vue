<template>
  <div class="page-container">
    <div class="section-title">区域流量对比</div>
    <div class="filter-bar">
      <label>日期:</label>
      <el-select v-model="date" style="width: 180px" @change="loadData">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
      <label>指标:</label>
      <el-select v-model="metric" style="width: 150px" @change="loadData">
        <el-option label="流量" value="flow" />
        <el-option label="平均速度" value="speed" />
        <el-option label="拥堵指数" value="congestion" />
      </el-select>
    </div>
    <div class="chart-row">
      <div class="dark-card flex-1">
        <div class="dark-card__title">区域{{ metricLabel }}对比</div>
        <div class="chart-box" ref="chartRef"></div>
      </div>
      <div class="dark-card flex-1">
        <div class="dark-card__title">区域数据明细</div>
        <el-table :data="tableData" size="small" stripe :max-height="450">
          <el-table-column prop="district" label="区域" min-width="80" />
          <el-table-column prop="value" :label="metricLabel" width="120" align="right">
            <template #default="{ row }">
              <span :style="{ color: row.value > avgValue ? '#F5222D' : '#52C41A' }">{{ row.value }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getRegionCompare } from '@/api/flow'
import { getAvailableDates } from '@/api/dashboard'

const date = ref('')
const dates = ref<string[]>([])
const metric = ref('flow')
const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null
const results = ref<any[]>([])

const metricLabel = computed(() => {
  const m: any = { flow: '流量', speed: '平均速度', congestion: '拥堵指数' }
  return m[metric.value] || '流量'
})

const tableData = computed(() => results.value[0]?.data || [])
const avgValue = computed(() => {
  const d = tableData.value
  if (!d.length) return 0
  return d.reduce((s: number, r: any) => s + r.value, 0) / d.length
})

onMounted(async () => {
  const res: any = await getAvailableDates()
  dates.value = res
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]
  await nextTick()
  chart = echarts.init(chartRef.value!)
  loadData()
  window.addEventListener('resize', () => chart?.resize())
})

async function loadData() {
  const res: any = await getRegionCompare(date.value, metric.value)
  results.value = res.results || []
  renderChart()
}

function renderChart() {
  const data = results.value[0]?.data || []
  chart?.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 80, right: 20, top: 20, bottom: 40 },
    xAxis: { type: 'category', data: data.map((d: any) => d.district), axisLabel: { color: '#8BA3C7', fontSize: 11, rotate: 30 } },
    yAxis: { type: 'value', axisLabel: { color: '#8BA3C7' }, splitLine: { lineStyle: { color: 'rgba(30,144,255,0.1)' } } },
    series: [{
      type: 'bar',
      data: data.map((d: any) => ({
        value: d.value,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#4FACFE' },
            { offset: 1, color: '#00F2FE' },
          ]),
          borderRadius: [4, 4, 0, 0],
        },
      })),
      barWidth: 30,
    }],
  })
}
</script>

<style scoped>
.chart-row { display: flex; gap: 12px; margin-top: 12px; }
.flex-1 { flex: 1; }
.chart-box { height: 450px; }
</style>
