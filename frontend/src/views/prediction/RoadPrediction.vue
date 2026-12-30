<template>
  <div class="page-container">
    <div class="section-title">路段拥堵预测</div>
    <div class="overview-kpi">
      <div class="kpi-card">
        <div class="kpi-card__value">{{ overview.road_coverage ?? '--' }}</div>
        <div class="kpi-card__label">预测路段覆盖数</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-card__value">{{ overview.total_records ? overview.total_records.toLocaleString() : '--' }}</div>
        <div class="kpi-card__label">预测记录总数</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-card__value">{{ ((overview.avg_confidence ?? 0) * 100).toFixed(1) }}<span class="kpi-card__unit">%</span></div>
        <div class="kpi-card__label">模拟置信度</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-card__value alert-red">{{ overview.alert_road_count ?? '--' }}</div>
        <div class="kpi-card__label">预警路段数</div>
      </div>
    </div>
    <div class="filter-bar">
      <label>路段搜索:</label>
      <el-input v-model="keyword" placeholder="输入路段名称" style="width: 200px" @keyup.enter="searchRoads" clearable />
      <el-button type="primary" @click="searchRoads">搜索</el-button>
    </div>

    <div class="pred-content">
      <div class="dark-card road-list">
        <div class="dark-card__title">路段列表</div>
        <el-table
          ref="roadTableRef"
          :data="roads"
          :row-key="(row: any) => row.roadsect_id"
          :current-row-key="selectedRoad?.roadsect_id"
          size="small"
          stripe
          highlight-current-row
          max-height="500"
          :empty-text="loadingRoads ? '加载中...' : '暂无预测路段数据'"
          @current-change="handleRoadSelect"
        >
          <el-table-column prop="roadsect_id" label="路段ID" width="96" />
          <el-table-column prop="road_name" label="路段名称" min-width="100" show-overflow-tooltip />
          <el-table-column prop="district" label="区域" width="80" />
          <el-table-column prop="direction" label="方向" width="65" />
        </el-table>
      </div>
      <div class="dark-card pred-chart-card">
        <div class="dark-card__title">
          {{ selectedRoad ? selectedRoad.road_name + ' 车速预测 · km/h' : '请选择路段' }}
        </div>
        <div class="chart-box" ref="chartRef"></div>
        <div v-if="selectedRoad" class="road-info-bar">
          <span>区域: {{ selectedRoad.district }}</span>
          <span>方向: {{ selectedRoad.direction }}</span>
          <span>拥堵阈值: {{ predData.road_info?.jam_speed }} km/h</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getDemoRoads, getPredictionOverview, getRoadPrediction } from '@/api/prediction'
import { ElMessage } from 'element-plus'

const overview = ref<any>({})
const keyword = ref('')
const loadingRoads = ref(false)
const roads = ref<any[]>([])
const allRoads = ref<any[]>([])
const selectedRoad = ref<any>(null)
const predData = ref<any>({})
const chartRef = ref<HTMLElement>()
const roadTableRef = ref()
let chart: echarts.ECharts | null = null

onMounted(async () => {
  try {
    overview.value = await getPredictionOverview() as any
  } catch (_err) {
    overview.value = {}
  }

  loadingRoads.value = true
  try {
    const roadRes: any = await getDemoRoads()

    const demoRoads = Array.isArray(roadRes) ? roadRes.slice(0, 4) : []
    allRoads.value = demoRoads
    roads.value = [...demoRoads]
  } catch (_err) {
    ElMessage.error('加载演示路段失败')
    allRoads.value = []
    roads.value = []
  } finally {
    loadingRoads.value = false
  }

  await nextTick()
  chart = echarts.init(chartRef.value!)

  if (roads.value.length > 0) {
    selectedRoad.value = roads.value[0]
    roadTableRef.value?.setCurrentRow?.(roads.value[0])
    await loadPrediction()
  } else {
    ElMessage.warning('未找到可展示的预测路段，请检查CSV数据')
  }

  window.addEventListener('resize', () => chart?.resize())
})

function searchRoads() {
  const kw = keyword.value.trim().toLowerCase()
  roads.value = !kw
    ? [...allRoads.value]
    : allRoads.value.filter((r: any) => {
      const name = String(r.road_name || '').toLowerCase()
      const district = String(r.district || '').toLowerCase()
      const direction = String(r.direction || '').toLowerCase()
      const rid = String(r.roadsect_id || '')
      return name.includes(kw) || district.includes(kw) || direction.includes(kw) || rid.includes(kw)
    })

  if (!roads.value.length) {
    selectedRoad.value = null
    predData.value = {}
    chart?.clear()
    return
  }

  const matchedCurrent = roads.value.find((r: any) => r.roadsect_id === selectedRoad.value?.roadsect_id)
  if (!matchedCurrent) {
    selectedRoad.value = roads.value[0]
    roadTableRef.value?.setCurrentRow?.(roads.value[0])
    loadPrediction()
  }
}

async function handleRoadSelect(row: any) {
  if (!row) return
  selectedRoad.value = row
  await loadPrediction()
}

async function loadPrediction() {
  if (!selectedRoad.value) return
  const res: any = await getRoadPrediction(selectedRoad.value.roadsect_id)
  if (!res || res.error) {
    ElMessage.error(res?.error || '预测数据加载失败')
    return
  }
  predData.value = res
  renderChart(res)
}

function renderChart(data: any) {
  if (!chart || !data.road_info) return
  const actualData = [...data.actual_speed]
  const predDataArr = [...data.predicted_speed]
  const timeLabels = [...(data.time_labels || [])]
  const jamLine = data.road_info.jam_speed

  // 去掉末尾连续空值，避免右侧出现大块无效留白
  while (
    timeLabels.length > 0
    && (actualData[actualData.length - 1] == null)
    && (predDataArr[predDataArr.length - 1] == null)
  ) {
    timeLabels.pop()
    actualData.pop()
    predDataArr.pop()
  }

  const labelStep = Math.max(1, Math.ceil(timeLabels.length / 12))

  const numericValues = [...(actualData || []), ...(predDataArr || [])]
    .filter((v: any) => typeof v === 'number' && Number.isFinite(v)) as number[]
  if (typeof jamLine === 'number' && Number.isFinite(jamLine)) {
    numericValues.push(jamLine)
  }

  let yMin: number | undefined
  let yMax: number | undefined
  if (numericValues.length > 0) {
    const baseMin = Math.min(...numericValues)
    const baseMax = Math.max(...numericValues)
    const span = Math.max(baseMax - baseMin, 1)
    const padding = span * 0.18
    yMin = Math.max(0, Number((baseMin - padding).toFixed(2)))
    yMax = Number((baseMax + padding).toFixed(2))
  }

  const series: any[] = [
    {
      name: '实际值', type: 'line', data: actualData, smooth: true, symbol: 'none',
      lineStyle: { width: 2, color: '#4FACFE' },
    },
    {
      name: '预测值', type: 'line', data: predDataArr, smooth: true, symbol: 'none',
      lineStyle: { width: 2, color: '#00F2FE', type: 'dashed' },
    },
  ]

  if (jamLine) {
    series.push({
      name: '拥堵阈值', type: 'line', data: Array(timeLabels.length).fill(jamLine),
      lineStyle: { width: 1, color: '#F5222D', type: 'dotted' }, symbol: 'none',
    })
  }

  chart.setOption({
    color: ['#4FACFE', '#00F2FE', '#F5222D'],
    tooltip: { trigger: 'axis' },
    legend: { textStyle: { color: '#8BA3C7' }, top: 0 },
    grid: { left: 56, right: 10, top: 40, bottom: 40, containLabel: false },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: timeLabels,
      axisLabel: {
        color: '#8BA3C7',
        fontSize: 10,
        interval: labelStep - 1,
        hideOverlap: true,
        formatter: (value: string) => value.slice(5).replace(' ', '\n'),
      },
    },
    yAxis: {
      type: 'value',
      min: yMin,
      max: yMax,
      axisLabel: { color: '#8BA3C7' },
      splitLine: { lineStyle: { color: 'rgba(30,144,255,0.1)' } },
    },
    series,
  })
}
</script>

<style scoped>
.overview-kpi {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.pred-content { display: flex; gap: 12px; margin-top: 12px; width: 100%; }
.road-list { width: 390px; flex-shrink: 0; }
.pred-chart-card { flex: 1; min-width: 0; }
.chart-box { height: 520px; }
.road-info-bar {
  display: flex; gap: 16px; margin-top: 8px; font-size: 12px; color: var(--text-secondary);
  border-top: 1px solid var(--border-color); padding-top: 8px;
}

@media (max-width: 1400px) {
  .overview-kpi { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .road-list { width: 365px; }
  .chart-box { height: 480px; }
}

@media (max-width: 900px) {
  .overview-kpi { grid-template-columns: 1fr; }
}
</style>
