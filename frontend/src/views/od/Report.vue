<template>
  <div class="page-container">
    <div class="section-title">重点路段溯源报告</div>
    <div class="filter-bar">
      <label>路段ID:</label>
      <el-input v-model="roadId" placeholder="输入路段ID" style="width: 160px" />
      <el-button type="primary" @click="loadReport">生成报告</el-button>
      <label>日期:</label>
      <el-select v-model="date" style="width: 180px">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
    </div>

    <div v-if="report.road_info" class="report-content">
      <div class="dark-card">
        <div class="dark-card__title">溯源报告摘要</div>
        <div class="report-summary">{{ report.summary }}</div>
      </div>
      <div class="report-grid">
        <div class="dark-card">
          <div class="dark-card__title">路段信息</div>
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="路段">{{ report.road_info.road_name }}</el-descriptions-item>
            <el-descriptions-item label="方向">{{ report.road_info.direction }}</el-descriptions-item>
            <el-descriptions-item label="区域">{{ report.road_info.district }}</el-descriptions-item>
            <el-descriptions-item label="平均速度">{{ report.road_info.avg_speed }} km/h</el-descriptions-item>
            <el-descriptions-item label="拥堵状态">
              <span :class="report.is_congested ? 'alert-red' : 'alert-green'">
                {{ report.is_congested ? '拥堵' : '畅通' }}
              </span>
            </el-descriptions-item>
            <el-descriptions-item label="高压指数">{{ report.pressure_index }}</el-descriptions-item>
          </el-descriptions>
        </div>
        <div class="dark-card">
          <div class="dark-card__title">上游流量来源（柱状图）</div>
          <div class="chart-box" ref="sankeyChartRef"></div>
        </div>
      </div>
      <div class="dark-card" style="margin-top: 12px;">
        <div class="dark-card__title">上游来源占比</div>
        <el-table :data="report.upstream_sources" size="small" stripe>
          <el-table-column prop="road_name" label="来源路段" min-width="100" show-overflow-tooltip />
          <el-table-column prop="district" label="区域" width="75" />
          <el-table-column prop="total_flow" label="流量" width="80" align="right" />
          <el-table-column prop="percentage" label="占比" width="80" align="center">
            <template #default="{ row }">{{ row.percentage }}%</template>
          </el-table-column>
        </el-table>
      </div>
    </div>
    <div v-else class="dark-card">
      <el-empty description="请输入路段ID生成溯源报告" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { getTraceReport } from '@/api/od'
import { getAvailableDates } from '@/api/dashboard'

const roadId = ref('')
const date = ref('')
const dates = ref<string[]>([])
const report = ref<any>({})
const sankeyChartRef = ref<HTMLElement | null>(null)
let sankeyChart: echarts.ECharts | null = null

function ensureSankeyChart() {
  if (!sankeyChartRef.value) return null
  if (!sankeyChart) {
    sankeyChart = echarts.init(sankeyChartRef.value)
  }
  return sankeyChart
}

function handleResize() {
  sankeyChart?.resize()
}

onMounted(async () => {
  const res: any = await getAvailableDates()
  dates.value = res
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  sankeyChart?.dispose()
  sankeyChart = null
})

async function loadReport() {
  if (!roadId.value) return
  const res: any = await getTraceReport(parseInt(roadId.value), date.value)
  report.value = res
  await nextTick()
  ensureSankeyChart()
  renderSankey(res)
}

function renderSankey(data: any) {
  const chart = ensureSankeyChart()
  if (!chart || !data.upstream_sources || !data.road_info) return
  const rows = [...(data.upstream_sources || [])]
    .map((s: any) => ({
      name: String(s.road_name || '').trim(),
      value: Number(s.total_flow) || 0,
    }))
    .filter((r: any) => r.name)
    .sort((a: any, b: any) => b.value - a.value)
    .slice(0, 12)

  if (!rows.length) {
    chart.clear()
    return
  }

  chart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { top: 20, left: 90, right: 20, bottom: 20 },
    xAxis: {
      type: 'value',
      axisLabel: { color: '#8BA3C7' },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } },
    },
    yAxis: {
      type: 'category',
      axisLabel: { color: '#8BA3C7' },
      data: rows.map((r: any) => r.name).reverse(),
    },
    series: [{
      type: 'bar',
      data: rows.map((r: any) => r.value).reverse(),
      barWidth: 14,
      itemStyle: { color: '#15c6ff' },
    }],
  }, true)
}
</script>

<style scoped>
.report-content { display: flex; flex-direction: column; gap: 12px; margin-top: 12px; }
.report-grid { display: flex; gap: 12px; margin-top: 0; }
.report-grid > .dark-card:first-child { flex: 1; }
.report-grid > .dark-card:last-child { flex: 1; }
.chart-box { height: 250px; }
.report-summary { font-size: 14px; color: var(--text-secondary); line-height: 1.8; padding: 8px 0; }
</style>
