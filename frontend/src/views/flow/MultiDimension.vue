<template>
  <div class="page-container">
    <div class="section-title">交通流量多维统计</div>
    <div class="filter-bar">
      <label>日期:</label>
      <el-select v-model="date" placeholder="选择日期" style="width: 180px" @change="loadData">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
    </div>
    <div class="chart-row">
      <div class="dark-card flex-1">
        <div class="dark-card__title">各类型道路 24h 流量分布</div>
        <div class="chart-box" ref="flowChartRef"></div>
      </div>
      <div class="dark-card flex-1">
        <div class="dark-card__title">各类型道路 24h 速度分布</div>
        <div class="chart-box" ref="speedChartRef"></div>
      </div>
    </div>
    <div class="dark-card" style="margin-top: 12px;">
      <div class="dark-card__title">总量趋势</div>
      <div class="chart-box-sm" ref="totalChartRef"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getMultiDimensionFlow } from '@/api/flow'
import { getAvailableDates } from '@/api/dashboard'

const date = ref('')
const dates = ref<string[]>([])
const flowChartRef = ref<HTMLElement>()
const speedChartRef = ref<HTMLElement>()
const totalChartRef = ref<HTMLElement>()
let flowChart: echarts.ECharts | null = null
let speedChart: echarts.ECharts | null = null
let totalChart: echarts.ECharts | null = null

const colors = ['#4FACFE', '#FA8C16', '#52C41A', '#F5222D']

onMounted(async () => {
  const res: any = await getAvailableDates()
  dates.value = res
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]

  await nextTick()
  flowChart = echarts.init(flowChartRef.value!)
  speedChart = echarts.init(speedChartRef.value!)
  totalChart = echarts.init(totalChartRef.value!)
  loadData()
  window.addEventListener('resize', () => { flowChart?.resize(); speedChart?.resize(); totalChart?.resize() })
})

async function loadData() {
  const res: any = await getMultiDimensionFlow(date.value)
  renderFlowChart(res)
  renderSpeedChart(res)
  renderTotalChart(res)
}

function baseOption() {
  return {
    tooltip: { trigger: 'axis' },
    legend: { textStyle: { color: '#8BA3C7', fontSize: 11 }, top: 0, type: 'scroll' },
    grid: { left: 50, right: 20, top: 35, bottom: 25 },
    xAxis: { type: 'category', axisLabel: { color: '#8BA3C7', fontSize: 10, interval: 11 }, splitLine: { lineStyle: { color: 'rgba(30,144,255,0.05)' } } },
    yAxis: { type: 'value', axisLabel: { color: '#8BA3C7' }, splitLine: { lineStyle: { color: 'rgba(30,144,255,0.1)' } } },
  }
}

function renderFlowChart(data: any) {
  flowChart?.setOption({
    ...baseOption(),
    xAxis: { ...baseOption().xAxis, data: data.time_labels },
    series: data.flow_series?.map((s: any, i: number) => ({
      name: s.name, type: 'bar', data: s.data, stack: 'flow',
      itemStyle: { color: colors[i], borderRadius: i === data.flow_series.length - 1 ? [2, 2, 0, 0] : [0, 0, 0, 0] },
    })),
  })
}

function renderSpeedChart(data: any) {
  speedChart?.setOption({
    ...baseOption(),
    xAxis: { ...baseOption().xAxis, data: data.time_labels },
    series: data.speed_series?.map((s: any, i: number) => ({
      name: s.name, type: 'line', data: s.data, smooth: true, symbol: 'none',
      lineStyle: { width: 1.5 }, itemStyle: { color: colors[i] },
    })),
  })
}

function renderTotalChart(data: any) {
  totalChart?.setOption({
    ...baseOption(),
    xAxis: { ...baseOption().xAxis, data: data.time_labels },
    series: [{
      name: data.total_series?.name || '总量', type: 'line', data: data.total_series?.data, smooth: true, symbol: 'none',
      lineStyle: { width: 2, color: '#4FACFE' },
      areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#4FACFE33' }, { offset: 1, color: '#4FACFE05' }]) },
    }],
  })
}
</script>

<style scoped>
.chart-row { display: flex; gap: 12px; }
.flex-1 { flex: 1; }
.chart-box { height: 350px; }
.chart-box-sm { height: 250px; }
</style>
