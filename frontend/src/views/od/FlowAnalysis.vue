<template>
  <div class="page-container">
    <div class="section-title">OD流向分析</div>
    <div class="filter-bar">
      <label>日期:</label>
      <el-select v-model="date" style="width: 180px" @change="loadData">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
    </div>
    <div class="od-content">
      <div v-if="mapEnabled" class="dark-card map-area">
        <div class="dark-card__title">OD流向飞线图</div>
        <div ref="mapRef" class="map-canvas"></div>
        <div v-if="mapError" class="map-error">
          <el-icon :size="28" color="#FA8C16"><WarningFilled /></el-icon>
          <p>{{ mapError }}</p>
          <p class="sub">可选地图图层，启用方式见 README</p>
        </div>
      </div>

      <div class="od-right-column" :class="{ expanded: !mapEnabled }">
        <div class="dark-card stats-area">
          <div class="dark-card__title">区域流量统计</div>
          <el-table :data="districtFlowList" size="small" stripe class="stats-table">
            <el-table-column prop="district" label="区域" min-width="80" />
            <el-table-column prop="total_flow" label="总流量" width="120" align="right">
              <template #default="{ row }">{{ row.total_flow?.toLocaleString() }}</template>
            </el-table-column>
          </el-table>
        </div>

        <div class="dark-card matrix-area">
          <div class="dark-card__title">OD矩阵热力图</div>
          <div class="chart-box" ref="matrixChartRef"></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getODMatrix } from '@/api/od'
import { getAvailableDates } from '@/api/dashboard'
import { getConfig } from '@/api/admin'
import { loadAmapSdk } from '@/utils/amap'

const date = ref('')
const dates = ref<string[]>([])
const odData = ref<any>({})
const matrixChartRef = ref<HTMLElement>()
const mapRef = ref<HTMLElement>()
const mapEnabled = Boolean(import.meta.env.VITE_AMAP_KEY)
const mapError = ref('')

let matrixChart: echarts.ECharts | null = null
let amapMap: any = null
let lineOverlays: any[] = []
let flowMarkers: any[] = []
let flowTexts: any[] = []
let flowParticles: any[] = []
let flowTimers: number[] = []
let resizeHandler: (() => void) | null = null

const districtFlowList = computed(() => {
  if (!odData.value.district_flow) return []
  return Object.entries(odData.value.district_flow).map(([district, total_flow]) => ({ district, total_flow }))
})

onMounted(async () => {
  const res: any = await getAvailableDates()
  dates.value = res
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]
  await nextTick()
  matrixChart = echarts.init(matrixChartRef.value!)
  if (mapEnabled) await initMap()
  await loadData()
  resizeHandler = () => {
    matrixChart?.resize()
    amapMap?.resize?.()
  }
  window.addEventListener('resize', resizeHandler)
})

onUnmounted(() => {
  if (resizeHandler) {
    window.removeEventListener('resize', resizeHandler)
    resizeHandler = null
  }
  clearFlowAnimations()
  lineOverlays.forEach((line) => line.setMap(null))
  flowMarkers.forEach((marker) => marker.setMap(null))
  flowTexts.forEach((text) => text.setMap(null))
  lineOverlays = []
  flowMarkers = []
  flowTexts = []
  if (amapMap) {
    amapMap.destroy()
    amapMap = null
  }
})

async function loadData() {
  const res: any = await getODMatrix(date.value)
  odData.value = res
  renderMatrix(res)
  renderFlyLines(res)
}

function renderMatrix(data: any) {
  if (!matrixChart || !data.districts) return
  const districts = data.districts
  matrixChart.setOption({
    tooltip: {
      formatter: (p: any) => `${districts[p.data[1]]} → ${districts[p.data[0]]}<br/>流量: ${p.data[2]}`
    },
    grid: { left: 80, right: 20, top: 10, bottom: 50 },
    xAxis: { type: 'category', data: districts, axisLabel: { color: '#8BA3C7', fontSize: 10, rotate: 30 } },
    yAxis: { type: 'category', data: districts, axisLabel: { color: '#8BA3C7', fontSize: 10 } },
    visualMap: {
      min: 0, max: Math.max(...data.matrix.flat().filter((v: number) => v > 0), 1),
      calculable: true, orient: 'horizontal', left: 'center', bottom: 0,
      inRange: { color: ['#0B1437', '#1a3a6a', '#4FACFE', '#00F2FE'] },
      textStyle: { color: '#8BA3C7' },
    },
    series: [{
      type: 'heatmap',
      data: data.matrix.flatMap((row: number[], i: number) =>
        row.map((v: number, j: number) => [j, i, v])
      ),
      label: { show: false },
    }],
  })
}

async function initMap() {
  mapError.value = ''
  try {
    const config: any = await getConfig()
    if (!import.meta.env.VITE_AMAP_KEY) {
      mapError.value = '未配置高德 API Key，地图无法初始化'
      return
    }

    const AMap = await loadAmapSdk({
      key: import.meta.env.VITE_AMAP_KEY,
      plugins: ['AMap.Scale', 'AMap.ToolBar'],
    })
    if (!mapRef.value) return

    amapMap = new AMap.Map(mapRef.value, {
      viewMode: '3D',
      zoom: Number(config.map_zoom || 10),
      center: [Number(config.map_center_lng || 114.0579), Number(config.map_center_lat || 22.5431)],
      mapStyle: config.map_theme === 'dark' ? 'amap://styles/darkblue' : 'amap://styles/normal',
      pitch: 25,
    })
    amapMap.addControl(new AMap.Scale())
    amapMap.addControl(new AMap.ToolBar({ position: 'RB' }))
  } catch (error: any) {
    mapError.value = error?.message || 'OD飞线图初始化失败'
  }
}

function renderFlyLines(data: any) {
  const AMapLib = (window as any).AMap
  if (!amapMap || !AMapLib || !Array.isArray(data?.lines)) return

  clearFlowAnimations()
  lineOverlays.forEach((line) => line.setMap(null))
  flowMarkers.forEach((marker) => marker.setMap(null))
  flowTexts.forEach((text) => text.setMap(null))
  lineOverlays = []
  flowMarkers = []
  flowTexts = []

  const validLines = data.lines.filter((line: any) => {
    const from = line.from_coord || []
    const to = line.to_coord || []
    return from[0] && from[1] && to[0] && to[1] && line.flow > 0
  })

  const maxFlow = Math.max(...validLines.map((line: any) => Number(line.flow || 0)), 1)

  const flowLabelHtml = (line: any, weight: number) => {
    const color = weight > 0.66 ? '#18f0ff' : weight > 0.33 ? '#4facfe' : '#8ac8ff'
    return `
      <div style="
        display:flex;
        align-items:center;
        gap:6px;
        padding:4px 8px;
        border-radius:999px;
        background:linear-gradient(135deg, rgba(7,20,52,0.9), rgba(10,32,78,0.78));
        border:1px solid rgba(86,178,255,0.35);
        box-shadow:0 6px 18px rgba(0,0,0,0.35);
        color:#e7f3ff;
        font-size:11px;
        font-weight:600;
        white-space:nowrap;
      ">
        <span style="width:7px;height:7px;border-radius:50%;background:${color};box-shadow:0 0 8px ${color};"></span>
        <span>${line.from} → ${line.to}</span>
        <span style="color:#93d4ff;">${Number(line.flow).toLocaleString()}</span>
      </div>
    `
  }

  validLines.forEach((line: any) => {
    const from = line.from_coord
    const to = line.to_coord
    const midLng = (from[0] + to[0]) / 2 + (Math.random() - 0.5) * 0.08
    const midLat = (from[1] + to[1]) / 2 + 0.05 + (Math.random() - 0.5) * 0.02
    const weight = Number(line.flow || 0) / maxFlow
    const strokeWeight = 1 + weight * 5

    const bezier = new AMapLib.BezierCurve({
      path: [from, [midLng, midLat], to],
      strokeColor: '#4FACFE',
      strokeOpacity: 0.85,
      strokeWeight,
      strokeStyle: 'solid',
      showDir: true,
      zIndex: 30,
    })
    bezier.setMap(amapMap)
    lineOverlays.push(bezier)

    const marker = new AMapLib.CircleMarker({
      center: to,
      radius: 4 + weight * 6,
      strokeColor: '#fff',
      strokeWeight: 1,
      fillColor: '#00F2FE',
      fillOpacity: 0.85,
      zIndex: 40,
    })
    marker.setMap(amapMap)
    flowMarkers.push(marker)

    const text = new AMapLib.Marker({
      position: to,
      anchor: 'bottom-center',
      offset: new AMapLib.Pixel(0, -12),
      content: flowLabelHtml(line, weight),
      zIndex: 55,
    })
    text.setMap(amapMap)
    flowTexts.push(text)

    const particleCount = weight > 0.6 ? 3 : weight > 0.3 ? 2 : 1
    for (let i = 0; i < particleCount; i++) {
      createFlowParticle(from, [midLng, midLat], to, weight, i / particleCount)
    }
  })
}

function createFlowParticle(
  p0: [number, number],
  p1: [number, number],
  p2: [number, number],
  weight: number,
  phase: number,
) {
  const AMapLib = (window as any).AMap
  const particle = new AMapLib.CircleMarker({
    center: p0,
    radius: 2 + weight * 2,
    strokeColor: '#ffffff',
    strokeWeight: 0.5,
    fillColor: '#00F2FE',
    fillOpacity: 0.95,
    zIndex: 60,
  })
  particle.setMap(amapMap)
  flowParticles.push(particle)

  let t = phase
  const speed = 0.008 + weight * 0.012
  const timer = window.setInterval(() => {
    t += speed
    if (t > 1) t -= 1
    particle.setCenter(getBezierPoint(t, p0, p1, p2))
  }, 50)
  flowTimers.push(timer)
}

function getBezierPoint(
  t: number,
  p0: [number, number],
  p1: [number, number],
  p2: [number, number],
): [number, number] {
  const k = 1 - t
  const lng = k * k * p0[0] + 2 * k * t * p1[0] + t * t * p2[0]
  const lat = k * k * p0[1] + 2 * k * t * p1[1] + t * t * p2[1]
  return [lng, lat]
}

function clearFlowAnimations() {
  flowTimers.forEach((timer) => window.clearInterval(timer))
  flowParticles.forEach((particle) => particle.setMap(null))
  flowTimers = []
  flowParticles = []
}
</script>

<style scoped>
.od-content {
  display: flex;
  gap: 12px;
  margin-top: 12px;
  align-items: stretch;
}

.map-area {
  flex: 1.6;
  position: relative;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.map-canvas {
  flex: 1;
  min-height: 520px;
  border: 1px solid rgba(30, 144, 255, 0.18);
  border-radius: 6px;
  margin-top: 4px;
  overflow: hidden;
}
.map-error {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  min-width: 280px;
  padding: 16px;
  background: rgba(11, 20, 55, 0.88);
  border: 1px dashed rgba(250, 140, 22, 0.6);
  border-radius: 8px;
  text-align: center;
}
.map-error p {
  color: var(--text-secondary);
  margin: 0;
}
.map-error .sub {
  font-size: 12px;
  opacity: 0.75;
}

.od-right-column {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.expanded { flex-direction: row; flex-wrap: wrap; }
.expanded .stats-area { flex: 0 1 360px; }
.expanded .chart-box { height: 420px; }
.expanded .matrix-area { min-width: 360px; }

.stats-area {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.stats-table {
  margin-top: 4px;
}

:deep(.stats-area .el-table) {
  --el-table-header-bg-color: rgba(13, 28, 61, 0.8);
}

.matrix-area {
  flex: 1;
  min-height: 0;
}

.chart-box {
  height: 250px;
}

@media (max-width: 1200px) {
  .od-content {
    flex-direction: column;
  }

  .map-canvas {
    min-height: 420px;
  }

  .chart-box {
    height: 280px;
  }
}
</style>
