<template>
  <div class="page-container">
    <div class="section-title">区域拥堵热力预测</div>
    <div class="filter-bar">
      <label>日期:</label>
      <el-select v-model="date" style="width: 180px" @change="loadData">
        <el-option v-for="d in dates" :key="d" :label="d" :value="d" />
      </el-select>
      <label style="margin-left: 12px;">时段:</label>
      <el-slider
        v-model="period"
        :min="1"
        :max="288"
        :step="1"
        style="width: 260px"
        @change="onPeriodChange"
      />
      <span class="period-label">{{ periodLabel }}</span>
      <el-button size="small" @click="togglePlay">{{ playing ? '暂停' : '播放' }}</el-button>
    </div>
    <div class="heatmap-content">
      <div v-if="mapEnabled" class="dark-card map-area">
        <div class="dark-card__title">拥堵热力图</div>
        <div ref="mapRef" class="map-canvas"></div>
        <div v-if="mapError" class="map-error">
          <el-icon :size="28" color="#FA8C16"><WarningFilled /></el-icon>
          <p>{{ mapError }}</p>
          <p class="sub">可选地图图层，启用方式见 README</p>
        </div>
      </div>
      <div class="dark-card table-area">
        <div class="dark-card__title">路段预测拥堵状态</div>
        <el-table :data="heatmapData" size="small" stripe max-height="500">
          <el-table-column prop="road_name" label="路段名称" min-width="100" show-overflow-tooltip />
          <el-table-column prop="district" label="区域" width="75" />
          <el-table-column prop="predicted_speed" label="预测速度" width="85" align="center" />
          <el-table-column prop="jam_speed" label="阈值" width="60" align="center" />
          <el-table-column prop="pressure_index" label="高压指数" width="80" align="center">
            <template #default="{ row }">
              <span :class="levelClass(row.level)">{{ row.pressure_index }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="level" label="状态" width="80" align="center">
            <template #default="{ row }">
              <span class="status-badge" :class="row.level">{{ levelText(row.level) }}</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { getPredictionHeatmap } from '@/api/prediction'
import { getAvailableDates } from '@/api/dashboard'
import { getConfig } from '@/api/admin'
import { loadAmapSdk } from '@/utils/amap'

const date = ref('')
const dates = ref<string[]>([])
const heatmapData = ref<any[]>([])
const mapRef = ref<HTMLElement>()
const mapEnabled = Boolean(import.meta.env.VITE_AMAP_KEY)
const mapError = ref('')
const period = ref(1)
const playing = ref(false)

let amapMap: any = null
let heatmapLayer: any = null
let playTimer: number | null = null
let loadingPeriod = false

const districtCenters: Record<string, [number, number]> = {
  '福田区': [114.0579, 22.5431],
  '罗湖区': [114.1312, 22.5482],
  '南山区': [113.9305, 22.5333],
  '盐田区': [114.2361, 22.5572],
  '宝安区': [113.883, 22.5553],
  '龙岗区': [114.2461, 22.72],
  '龙华区': [114.0375, 22.655],
  '坪山区': [114.3473, 22.7075],
  '光明新区': [113.936, 22.7495],
  '光明区': [113.936, 22.7495],
  '大鹏新区': [114.4753, 22.594],
}

const periodLabel = computed(() => {
  const totalMinutes = (period.value - 1) * 5
  const hh = String(Math.floor(totalMinutes / 60)).padStart(2, '0')
  const mm = String(totalMinutes % 60).padStart(2, '0')
  return `${hh}:${mm}`
})

function levelClass(level: string) {
  const m: any = { serious: 'alert-red', congested: 'alert-orange', slow: 'alert-yellow', smooth: 'alert-green' }
  return m[level] || ''
}
function levelText(level: string) {
  const m: any = { serious: '严重拥堵', congested: '拥堵', slow: '缓行', smooth: '畅通' }
  return m[level] || level
}

onMounted(async () => {
  const res: any = await getAvailableDates()
  dates.value = res
  if (dates.value.length) date.value = dates.value[dates.value.length - 1]
  if (mapEnabled) await initMap()
  await loadData()
})

onUnmounted(() => {
  stopPlayback()
  if (amapMap) {
    amapMap.destroy()
    amapMap = null
  }
  heatmapLayer = null
})

async function loadData() {
  if (loadingPeriod) return
  loadingPeriod = true
  try {
    const res: any = await getPredictionHeatmap(date.value, period.value)
    heatmapData.value = (res || []).sort((a: any, b: any) => b.pressure_index - a.pressure_index)
    renderHeatmapLayer(heatmapData.value)
  } finally {
    loadingPeriod = false
  }
}

function onPeriodChange() {
  loadData()
}

function togglePlay() {
  if (playing.value) {
    stopPlayback()
  } else {
    startPlayback()
  }
}

function startPlayback() {
  if (playTimer) return
  playing.value = true
  playTimer = window.setInterval(async () => {
    period.value = period.value >= 288 ? 1 : period.value + 1
    await loadData()
  }, 900)
}

function stopPlayback() {
  playing.value = false
  if (playTimer) {
    window.clearInterval(playTimer)
    playTimer = null
  }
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
      plugins: ['AMap.Scale', 'AMap.ToolBar', 'AMap.HeatMap'],
    })
    if (!mapRef.value) return

    const mapStyle = config.map_theme === 'dark' ? 'amap://styles/darkblue' : 'amap://styles/normal'
    amapMap = new AMap.Map(mapRef.value, {
      viewMode: '3D',
      zoom: Number(config.map_zoom || 11),
      center: [Number(config.map_center_lng || 114.0579), Number(config.map_center_lat || 22.5431)],
      mapStyle,
      pitch: 20,
    })
    amapMap.addControl(new AMap.Scale())
    amapMap.addControl(new AMap.ToolBar({ position: 'RB' }))
    heatmapLayer = new AMap.HeatMap(amapMap, {
      radius: 35,
      opacity: [0.2, 0.85],
      gradient: {
        0.3: '#52C41A',
        0.5: '#FADB14',
        0.7: '#FA8C16',
        1.0: '#F5222D',
      },
    })
  } catch (error: any) {
    mapError.value = error?.message || '热力图初始化失败'
  }
}

function renderHeatmapLayer(list: any[]) {
  if (!heatmapLayer || !Array.isArray(list)) return

  const points = list
    .map((item: any) => {
      const center = districtCenters[item.district]
      if (!center) return null
      const weight = Math.max(1, Math.min(100, Number(item.pressure_index || 0) * 30))
      const offsetSeed = Number(item.roadsect_id || 0)
      const offsetLng = ((offsetSeed % 17) - 8) * 0.0018
      const offsetLat = ((offsetSeed % 23) - 11) * 0.0015
      return {
        lng: center[0] + offsetLng,
        lat: center[1] + offsetLat,
        count: weight,
      }
    })
    .filter(Boolean)

  heatmapLayer.setDataSet({
    data: points as any,
    max: 100,
  })
}
</script>

<style scoped>
.heatmap-content { display: flex; gap: 12px; margin-top: 12px; }
.period-label {
  display: inline-block;
  min-width: 48px;
  text-align: center;
  font-size: 12px;
  color: var(--text-secondary);
}
.map-area {
  width: 50%;
  position: relative;
}
.map-canvas {
  height: 400px;
  border: 1px solid rgba(30, 144, 255, 0.18);
  border-radius: 6px;
  margin-top: 8px;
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
.table-area { flex: 1; }
</style>
