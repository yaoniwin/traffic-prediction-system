<template>
  <div class="page-container road-management-container">
    <div class="section-title">数据管理</div>

    <!-- 数据统计 -->
    <div class="kpi-row">
      <div class="kpi-card">
        <div class="kpi-card__value">{{ stats.road_attr_count?.toLocaleString() }}</div>
        <div class="kpi-card__label">路段属性记录</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-card__value">{{ stats.road_speed_count?.toLocaleString() }}</div>
        <div class="kpi-card__label">速度数据记录</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-card__value">{{ stats.prediction_count?.toLocaleString() }}</div>
        <div class="kpi-card__label">预测数据记录</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-card__value">{{ stats.user_count }}</div>
        <div class="kpi-card__label">系统用户数</div>
      </div>
    </div>

    <div class="table-toolbar">
      <div class="toolbar-left">
        <el-input
          v-model="roadQuery.keyword"
          placeholder="搜索路段名称/编号..."
          clearable
          style="width: 240px"
          @keyup.enter="loadRoads(1)"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="roadQuery.district" clearable placeholder="区域" style="width: 140px">
          <el-option v-for="d in districtList" :key="d" :label="d" :value="d" />
        </el-select>
        <el-select v-model="roadQuery.road_type" clearable placeholder="道路类型" style="width: 130px">
          <el-option label="高速公路" :value="1" />
          <el-option label="主干道" :value="2" />
          <el-option label="次干道" :value="3" />
          <el-option label="支路" :value="4" />
        </el-select>
        <el-button type="primary" @click="loadRoads(1)">查询</el-button>
      </div>
      <el-button type="primary" color="#00e5ff" plain @click="handleAddRoad">
        <el-icon><Plus /></el-icon>
        <span>新增路段</span>
      </el-button>
    </div>

    <el-table :data="roadData.data" class="cyber-table" stripe border height="calc(100vh - 330px)">
      <el-table-column prop="roadsect_id" label="ID" width="100" align="center" />
      <el-table-column prop="road_name" label="路段名称" min-width="140" show-overflow-tooltip>
        <template #default="{ row }">
          <span class="highlight-text">{{ row.road_name }}</span>
        </template>
      </el-table-column>
      <el-table-column label="起终点" min-width="220">
        <template #default="{ row }">
          <span class="node-text">{{ row.from }}</span>
          <el-icon class="node-arrow"><Right /></el-icon>
          <span class="node-text">{{ row.to }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="direction" label="方向" width="84" align="center" />
      <el-table-column prop="road_type" label="类型" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.road_type === '主干道' ? 'success' : 'info'" effect="dark" size="small">
            {{ row.road_type }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="district" label="区域" width="100" align="center">
        <template #default="{ row }">
          <el-tag
            effect="plain"
            color="rgba(30, 144, 255, 0.1)"
            style="border-color: #00e5ff; color: #00e5ff"
            size="small"
          >
            {{ row.district }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="jam_speed" label="拥堵阈值" width="100" align="center">
        <template #default="{ row }">
          <span class="speed-value">{{ row.jam_speed }}</span> km/h
        </template>
      </el-table-column>
      <el-table-column prop="length" label="长度(m)" width="100" align="center" />

      <el-table-column label="操作" width="120" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">
            <el-icon><Edit /></el-icon>
          </el-button>
          <el-button link type="danger" size="small" @click="removeRoad(row)">
            <el-icon><Delete /></el-icon>
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-container">
      <el-pagination
        v-if="roadData.total > 20"
        background
        layout="total, prev, pager, next, jumper"
        :total="roadData.total"
        :page-size="20"
        :current-page="roadQuery.page"
        @current-change="loadRoads"
      />
    </div>

    <el-dialog v-model="editVisible" title="编辑路段属性" width="520px">
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="路段名称"><el-input v-model="editForm.road_name" /></el-form-item>
        <el-form-item label="起点"><el-input v-model="editForm.from" /></el-form-item>
        <el-form-item label="终点"><el-input v-model="editForm.to" /></el-form-item>
        <el-form-item label="方向"><el-input v-model="editForm.direction" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editForm.road_type_code" style="width: 100%">
            <el-option label="高速公路" :value="1" />
            <el-option label="主干道" :value="2" />
            <el-option label="次干道" :value="3" />
            <el-option label="支路" :value="4" />
          </el-select>
        </el-form-item>
        <el-form-item label="区域"><el-input v-model="editForm.district" /></el-form-item>
        <el-form-item label="阈值"><el-input-number v-model="editForm.jam_speed" :min="0" :precision="2" style="width: 100%" /></el-form-item>
        <el-form-item label="长度(m)"><el-input-number v-model="editForm.length" :min="0" :precision="2" style="width: 100%" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" @click="submitEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Right, Edit, Delete, Plus } from '@element-plus/icons-vue'
import { getStats, queryRoads, getDistricts, updateRoad, deleteRoad } from '@/api/admin'

const stats = ref<any>({})
const districtList = ref<string[]>([])

const roadQuery = reactive({ keyword: '', district: '', road_type: undefined as number | undefined, page: 1 })
const roadData = ref<any>({ data: [], total: 0 })
const editVisible = ref(false)
const editForm = reactive<any>({
  roadsect_id: 0,
  road_name: '',
  from: '',
  to: '',
  direction: '',
  road_type_code: 2,
  district: '',
  jam_speed: 0,
  length: 0,
})

onMounted(async () => {
  const [s, d]: any[] = await Promise.all([getStats(), getDistricts()])
  stats.value = s
  districtList.value = d
  loadRoads(1)
})

async function loadRoads(page: number) {
  roadQuery.page = page
  const res: any = await queryRoads(roadQuery)
  roadData.value = res
}

function openEdit(row: any) {
  Object.assign(editForm, {
    roadsect_id: row.roadsect_id,
    road_name: row.road_name,
    from: row.from,
    to: row.to,
    direction: row.direction,
    road_type_code: row.road_type_code,
    district: row.district,
    jam_speed: Number(row.jam_speed ?? 0),
    length: Number(row.length ?? 0),
  })
  editVisible.value = true
}

async function submitEdit() {
  await updateRoad(editForm.roadsect_id, {
    road_name: editForm.road_name,
    from: editForm.from,
    to: editForm.to,
    direction: editForm.direction,
    road_type_code: editForm.road_type_code,
    district: editForm.district,
    jam_speed: editForm.jam_speed,
    length: editForm.length,
  })
  ElMessage.success('保存成功')
  editVisible.value = false
  await loadRoads(roadQuery.page)
}

async function removeRoad(row: any) {
  await ElMessageBox.confirm(`确认删除路段 ${row.road_name}（${row.roadsect_id}）吗？`, '删除确认', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning',
  })
  await deleteRoad(row.roadsect_id)
  ElMessage.success('删除成功')
  await loadRoads(roadQuery.page)
}

function handleAddRoad() {
  ElMessage.info('新增路段功能可按需继续补充表单与后端接口')
}
</script>

<style scoped>
.road-management-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.kpi-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.table-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.toolbar-left {
  display: flex;
  gap: 10px;
  align-items: center;
  flex-wrap: wrap;
}

.cyber-table {
  background: transparent !important;
  --el-table-border-color: rgba(0, 229, 255, 0.1);
  --el-table-header-bg-color: rgba(0, 229, 255, 0.05);
  --el-table-tr-bg-color: transparent;
  color: rgba(255, 255, 255, 0.75);

  :deep(th.el-table__cell) {
    color: #00e5ff;
    font-weight: 600;
    letter-spacing: 1px;
    border-bottom: 1px solid rgba(0, 229, 255, 0.3);
  }

  :deep(td.el-table__cell) {
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    padding: 9px 6px;
  }

  :deep(.el-table__body tr:hover > td) {
    background-color: rgba(0, 229, 255, 0.08) !important;
  }

  .highlight-text { color: #fff; font-weight: 500; }
  .node-text { color: #a0cfff; }
  .node-arrow { margin: 0 8px; color: rgba(255, 255, 255, 0.35); font-size: 12px; vertical-align: middle; }
  .speed-value { color: #ffeb3b; font-family: monospace; font-size: 14px; }
}

.pagination-container {
  display: flex;
  justify-content: flex-end;

  :deep(.el-pagination.is-background .el-pager li:not(.is-active)) {
    background-color: rgba(255, 255, 255, 0.05);
    color: #fff;
  }

  :deep(.el-pagination.is-background .el-pager li.is-active) {
    background-color: #00e5ff;
    color: #000;
  }
}

@media (max-width: 1200px) {
  .table-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .pagination-container {
    justify-content: center;
  }
}
</style>
