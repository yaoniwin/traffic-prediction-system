<template>
  <div class="page-container dashboard-page">
    <!-- 日期选择 -->
    <div class="dashboard-toolbar">
      <el-select v-model="selectedDate" placeholder="选择日期" style="width: 200px" @change="loadAll">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
      <span class="toolbar-info">综合态势大屏</span>
    </div>

    <!-- KPI 卡片 -->
    <div class="kpi-row">
      <div class="kpi-card animate-in">
        <div class="kpi-card__value">{{ kpi.congestion_index }}</div>
        <div class="kpi-card__label">全网拥堵指数</div>
      </div>
      <div class="kpi-card animate-in">
        <div class="kpi-card__value">{{ kpi.avg_speed }}<span class="kpi-card__unit">km/h</span></div>
        <div class="kpi-card__label">路网平均速度</div>
      </div>
      <div class="kpi-card animate-in">
        <div class="kpi-card__value">{{ kpi.road_count?.toLocaleString() }}</div>
        <div class="kpi-card__label">监测路段数</div>
      </div>
      <div class="kpi-card animate-in">
        <div class="kpi-card__value">{{ kpi.data_count?.toLocaleString() }}</div>
        <div class="kpi-card__label">累计车流量</div>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="dashboard-grid">
      <!-- 左侧: 区域排行 + 高压路段 -->
      <div class="grid-left">
        <div class="dark-card">
          <div class="dark-card__title">地区拥堵指数排行</div>
          <div class="chart-container" ref="districtChartRef"></div>
        </div>
        <div class="dark-card">
          <div class="dark-card__title">拥堵预警</div>
          <div class="alert-list">
            <div v-for="(a, i) in alerts.slice(0, 15)" :key="i" class="alert-item" :class="'alert-' + a.level">
              <span class="alert-dot"></span>
              <span class="alert-text">{{ a.message }}</span>
            </div>
            <el-empty v-if="!alerts.length" description="暂无预警" :image-size="60" />
          </div>
        </div>
      </div>

      <!-- 中间: 地图 -->
      <div class="grid-center">
        <div class="dark-card map-card">
          <div class="dark-card__title">{{ mapError ? '分时车速 · km/h' : '全域态势感知' }}</div>
          <div ref="mapRef" class="map-canvas"></div>
        </div>
      </div>

      <!-- 右侧: 高压路段 + 路网健康 -->
      <div class="grid-right">
        <div class="dark-card">
          <div class="dark-card__title">高压路段 TOP 10</div>
          <el-table :data="highPressureRoads.slice(0, 10)" size="small" stripe height="100%">
            <el-table-column prop="rank" label="#" width="35" />
            <el-table-column prop="road_name" label="路段" min-width="90" show-overflow-tooltip />
            <el-table-column prop="avg_speed" label="速度" width="60" align="center">
              <template #default="{ row }">
                <span :class="row.pressure_index > 2 ? 'alert-red' : 'alert-orange'">{{ row.avg_speed }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="pressure_index" label="高压" width="55" align="center">
              <template #default="{ row }">
                <span :class="row.pressure_index > 2 ? 'alert-red' : 'alert-orange'">{{ row.pressure_index }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <div class="dark-card">
          <div class="dark-card__title">路网健康分析</div>
          <div class="health-grid">
            <div class="chart-container chart-pie" ref="healthChartRef"></div>
            <div class="health-score">
              <span class="score-value">{{ health.health_score }}</span>
              <span class="score-label">健康评分</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部: 24h流量分布 -->
    <div class="dashboard-bottom">
      <div class="dark-card">
        <div class="dark-card__title">
          24小时流量时空分布
          <el-radio-group v-model="flowDimension" size="small" style="margin-left: auto;">
            <el-radio-button value="type">按道路类型</el-radio-button>
            <el-radio-button value="district">按区域</el-radio-button>
          </el-radio-group>
        </div>
        <div class="chart-container chart-flow" ref="flowChartRef"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getHourlySpeeds, getKpi, getDistrictRanking, getHighPressureRoads, getAlerts, getFlowDistribution, getHealth, getAvailableDates } from '@/api/dashboard'
import { getConfig } from '@/api/admin'
import { loadAmapSdk } from '@/utils/amap'

const selectedDate = ref('')
const dates = ref<string[]>([])
const kpi = ref<any>({})
const districtRanking = ref<any[]>([])
const highPressureRoads = ref<any[]>([])
const alerts = ref<any[]>([])
const health = ref<any>({})
const flowDimension = ref('type')

const districtChartRef = ref<HTMLElement>()
const healthChartRef = ref<HTMLElement>()
const flowChartRef = ref<HTMLElement>()
const mapRef = ref<HTMLElement>()
const mapError = ref('')

let districtChart: echarts.ECharts | null = null
let healthChart: echarts.ECharts | null = null
let flowChart: echarts.ECharts | null = null
let amapMap: any = null
let amapMarkers: any[] = []

const districtCenters: Record<string, [number, number]> = {
  '福田区': [114.055, 22.541],
  '罗湖区': [114.131, 22.548],
  '南山区': [113.93, 22.533],
  '盐田区': [114.235, 22.557],
  '宝安区': [113.889, 22.555],
  '龙岗区': [114.246, 22.721],
  '龙华区': [114.045, 22.698],
  '坪山区': [114.346, 22.699],
  '光明新区': [113.936, 22.748],
  '光明区': [113.936, 22.748],
  '大鹏新区': [114.48, 22.59],
}

onMounted(async () => {
  const res: any = await getAvailableDates()
  dates.value = res
  if (dates.value.length) {
    selectedDate.value = dates.value[dates.value.length - 1]
  }

  initCharts()
  await initMap()
  await loadAll()

  window.addEventListener('resize', resize)
})

let speedChart: echarts.ECharts | null = null
function resize() {
  for (const chart of [districtChart, healthChart, flowChart, speedChart]) chart?.resize()
  amapMap?.resize()
}

onUnmounted(() => {
  window.removeEventListener('resize', resize)
  for (const chart of [districtChart, healthChart, flowChart, speedChart]) chart?.dispose()
  amapMarkers.forEach(m => m.setMap(null))
  amapMarkers = []
  if (amapMap) {
    amapMap.destroy()
    amapMap = null
  }
})

async function loadAll() {
  const [kpiRes, rankRes, hpRes, alertRes, healthRes, flowRes] = await Promise.all([
    getKpi(selectedDate.value),
    getDistrictRanking(selectedDate.value),
    getHighPressureRoads(selectedDate.value, 20),
    getAlerts(selectedDate.value),
    getHealth(selectedDate.value),
    getFlowDistribution(selectedDate.value, flowDimension.value),
  ])
  kpi.value = kpiRes
  districtRanking.value = rankRes as any
  highPressureRoads.value = hpRes as any
  alerts.value = alertRes as any
  health.value = healthRes
  await nextTick()
  renderDistrictChart(rankRes as any)
  renderHealthChart(healthRes as any)
  renderFlowChart(flowRes as any)
  if (mapError.value && mapRef.value) {
    speedChart ??= echarts.init(mapRef.value)
    const rows: any = await getHourlySpeeds(selectedDate.value)
    const districts = [...new Set<string>(rows.map((r: any) => r.district))]
    speedChart.setOption({
      tooltip: { formatter: ({ data }: any) => districts[data[1]] + ' · ' + data[0] + '时 · ' + data[2] + ' km/h' },
      grid: { top: 16, left: 76, right: 16, bottom: 72 },
      xAxis: { type: 'category', data: Array.from({length: 24}, (_, h) => h + '时'), axisLabel: { color: '#adc5e2', interval: 2 } },
      yAxis: { type: 'category', data: districts, axisLabel: { color: '#adc5e2', interval: 0 } },
      visualMap: {
        min: 10, max: 55, orient: 'horizontal', left: 'center', bottom: 4,
        text: ['55+', '≤10'], textStyle: { color: '#adc5e2' },
        inRange: { color: ['#ff6859', '#ffb554', '#22599c', '#079bbe', '#29e4d5'] },
      },
      series: [{
        type: 'heatmap', itemStyle: { borderColor: '#101f3e', borderWidth: 2 },
        data: rows.map((r: any) => [r.hour, districts.indexOf(r.district), r.speed]),
      }],
    })
  } else {
    renderDistrictMarkers(rankRes as any)
  }
}

watch(flowDimension, async () => {
  const res: any = await getFlowDistribution(selectedDate.value, flowDimension.value)
  renderFlowChart(res)
})

function initCharts() {
  if (districtChartRef.value) districtChart = echarts.init(districtChartRef.value)
  if (healthChartRef.value) healthChart = echarts.init(healthChartRef.value)
  if (flowChartRef.value) flowChart = echarts.init(flowChartRef.value)
}

function renderDistrictChart(data: any[]) {
  if (!districtChart) return
  districtChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 80, right: 20, top: 10, bottom: 20 },
    xAxis: { type: 'value', axisLabel: { color: '#8BA3C7' }, splitLine: { lineStyle: { color: 'rgba(30,144,255,0.1)' } } },
    yAxis: { type: 'category', inverse: true, data: data.map(d => d.district), axisLabel: { color: '#8BA3C7', fontSize: 11 } },
    series: [{
      type: 'bar',
      data: data.map(d => d.congestion_index),
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: '#4FACFE' },
          { offset: 1, color: '#00F2FE' },
        ]),
        borderRadius: [0, 4, 4, 0],
      },
      barWidth: 14,
    }],
  })
}

function renderHealthChart(data: any) {
  if (!healthChart) return
  healthChart.setOption({
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie',
      radius: ['42%', '62%'],
      center: ['50%', '46%'],
      data: [
        { value: data.smooth, name: '畅通', itemStyle: { color: '#52C41A' } },
        { value: data.slow, name: '缓行', itemStyle: { color: '#FADB14' } },
        { value: data.congested, name: '拥堵', itemStyle: { color: '#FA8C16' } },
        { value: data.serious, name: '严重拥堵', itemStyle: { color: '#F5222D' } },
      ],
      label: { color: '#8BA3C7', fontSize: 10 },
      labelLine: { lineStyle: { color: 'rgba(30,144,255,0.3)' } },
    }],
  })
}

function renderFlowChart(data: any) {
  if (!flowChart) return
  const colors = ['#4FACFE', '#00F2FE', '#FA8C16', '#F5222D', '#52C41A', '#FADB14', '#722ED1', '#13C2C2', '#EB2F96', '#2F54EB']
  flowChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: data.series?.map((s: any) => s.name), textStyle: { color: '#8BA3C7', fontSize: 11 }, top: 0, type: 'scroll' },
    grid: { left: 50, right: 20, top: 35, bottom: 25 },
    xAxis: { type: 'category', data: data.time_labels, axisLabel: { color: '#8BA3C7', fontSize: 10, interval: 11 }, splitLine: { lineStyle: { color: 'rgba(30,144,255,0.05)' } } },
    yAxis: { type: 'value', axisLabel: { color: '#8BA3C7' }, splitLine: { lineStyle: { color: 'rgba(30,144,255,0.1)' } } },
    series: data.series?.map((s: any, i: number) => ({
      name: s.name,
      type: 'line',
      data: s.data,
      smooth: true,
      symbol: 'none',
      lineStyle: { width: 1.5 },
      itemStyle: { color: colors[i % colors.length] },
      areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: colors[i % colors.length] + '33' },
        { offset: 1, color: colors[i % colors.length] + '05' },
      ]) },
    })),
  })
}

async function initMap() {
  mapError.value = ''
  try {
    const config: any = await getConfig()
    const key = import.meta.env.VITE_AMAP_KEY
    if (!key) {
      mapError.value = '未配置高德 API Key，地图无法初始化'
      return
    }

    const AMap = await loadAmapSdk({
      key,
      plugins: ['AMap.Scale', 'AMap.ToolBar'],
    })

    if (!mapRef.value) return

    const centerLng = Number(config.map_center_lng || 114.0579)
    const centerLat = Number(config.map_center_lat || 22.5431)
    const zoom = Number(config.map_zoom || 11)
    const mapStyle = config.map_theme === 'dark' ? 'amap://styles/darkblue' : 'amap://styles/normal'

    amapMap = new AMap.Map(mapRef.value, {
      viewMode: '3D',
      zoom,
      center: [centerLng, centerLat],
      mapStyle,
      pitch: 20,
    })

    amapMap.addControl(new AMap.Scale())
    amapMap.addControl(new AMap.ToolBar({ position: 'RB' }))
    renderDistrictMarkers(districtRanking.value)
  } catch (error: any) {
    mapError.value = error?.message || '地图初始化失败'
  }
}

function getMarkerColor(value: number) {
  if (value >= 2) return '#F5222D'
  if (value >= 1.5) return '#FA8C16'
  if (value >= 1) return '#FADB14'
  return '#52C41A'
}

function renderDistrictMarkers(list: any[]) {
  const AMapRef = (window as any).AMap
  if (!amapMap || !AMapRef || !Array.isArray(list)) return

  amapMarkers.forEach(m => m.setMap(null))
  amapMarkers = []

  list.forEach((item: any) => {
    const district = item.district || ''
    const center = districtCenters[district] || districtCenters[`${district}区`]
    if (!center) return

    const color = getMarkerColor(Number(item.congestion_index || 0))
    const marker = new AMapRef.CircleMarker({
      center,
      radius: 10,
      strokeColor: '#fff',
      strokeWeight: 1,
      fillColor: color,
      fillOpacity: 0.85,
      zIndex: 20,
      bubble: true,
    })

    marker.setMap(amapMap)
    amapMarkers.push(marker)

    const labelHtml = `<div style="padding:2px 6px;border-radius:4px;background:rgba(6,17,48,0.85);border:1px solid rgba(79,172,254,0.35);color:#dce8ff;font-size:12px;white-space:nowrap;">${district} ${Number(item.congestion_index || 0).toFixed(2)}</div>`

    if (typeof marker.setLabel === 'function') {
      marker.setLabel({
        direction: 'top',
        offset: new AMapRef.Pixel(0, -2),
        content: labelHtml,
      })
    } else {
      const textMarker = new AMapRef.Marker({
        position: center,
        offset: new AMapRef.Pixel(0, -26),
        content: labelHtml,
        bubble: true,
      })
      textMarker.setMap(amapMap)
      amapMarkers.push(textMarker)
    }
  })
}
</script>

<style scoped lang="scss">
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
  padding: 12px 16px;
  overflow: auto;
}

.dashboard-toolbar {
  display: flex;
  align-items: center;
  gap: 16px;

  .toolbar-info {
    font-size: 14px;
    color: var(--text-secondary);
  }
}

.kpi-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  flex-shrink: 0;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: 280px 1fr 320px;
  gap: 12px;
  flex: 1 1 auto;
  min-height: 400px;
  overflow: hidden;
}

.grid-left, .grid-right {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
  overflow: hidden;

  .dark-card {
    flex: 1 1 50%;
    min-height: 0;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
}

.grid-center {
  min-height: 0;

  .dark-card { height: 100%; display: flex; flex-direction: column; }
}

.map-card {
  flex: 1;
  position: relative;
}

.map-canvas {
  flex: 1;
  min-height: 260px;
  border-radius: 6px;
  margin-top: 8px;
  overflow: hidden;
  border: 1px solid rgba(30, 144, 255, 0.18);
}

.chart-container {
  flex: 1;
  min-height: 180px;
}

.chart-pie { min-height: 150px; }
.chart-flow {
  flex: 1;
  min-height: 0;
}

.alert-list {
  flex: 1;
  overflow-y: auto;
  min-height: 0;

  &::-webkit-scrollbar { width: 4px; }
  &::-webkit-scrollbar-thumb { background: rgba(30, 144, 255, 0.4); border-radius: 2px; }
}

.alert-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 6px 0;
  font-size: 12px;
  color: var(--text-secondary);
  border-bottom: 1px solid rgba(30, 144, 255, 0.1);
  animation: slideUp 0.3s ease-out;

  .alert-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    flex-shrink: 0;
    margin-top: 5px;
  }

  &.alert-red .alert-dot { background: var(--accent-red); box-shadow: 0 0 6px var(--accent-red); }
  &.alert-orange .alert-dot { background: var(--accent-orange); box-shadow: 0 0 6px var(--accent-orange); }
  &.alert-yellow .alert-dot { background: var(--accent-yellow); box-shadow: 0 0 6px var(--accent-yellow); }
}

.health-grid {
  display: flex;
  flex: 1;
  min-height: 0;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.health-grid .chart-pie {
  width: 88%;
  min-height: 90px;
  max-height: 170px;
}

.health-score {
  text-align: center;
  min-width: 70px;
  margin-top: 2px;

  .score-value {
    display: block;
    font-size: 28px;
    font-weight: 700;
    background: var(--gradient-blue);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .score-label {
    font-size: 11px;
    color: var(--text-secondary);
  }
}

.dashboard-bottom {
  flex-shrink: 0;
  height: 220px;

  .dark-card { height: 100%; display: flex; flex-direction: column; }
}
</style>
