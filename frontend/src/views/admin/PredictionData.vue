<template>
  <div class="page-container user-management-container">
    <div class="section-title">用户管理</div>

    <el-row :gutter="16" class="main-grid">
      <el-col :span="16" :xs="24" :sm="24" :md="16">
        <el-card class="cyber-card" shadow="never">
          <template #header>
            <div class="card-header">
              <span class="title"><el-icon><User /></el-icon> 用户列表</span>
              <el-button type="primary" color="#00e5ff" plain size="small" @click="showAddUser = true">
                <el-icon><Plus /></el-icon>
                新增用户
              </el-button>
            </div>
          </template>

          <el-table :data="users" class="cyber-table" height="calc(100vh - 260px)">
            <el-table-column prop="id" label="ID" width="70" align="center" />
            <el-table-column prop="username" label="用户名" min-width="150" />
            <el-table-column prop="role" label="角色" width="120" align="center">
              <template #default="{ row }">
                <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" effect="dark" size="small">
                  {{ row.role === 'admin' ? '管理员' : '普通用户' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="110" align="center">
              <template #default="{ row }">
                <el-tag :type="row.status === 'active' ? 'success' : 'warning'" effect="dark" size="small">
                  {{ row.status === 'active' ? '启用' : '停用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="last_login" label="最后登录" width="170">
              <template #default="{ row }">
                <span>{{ row.last_login || '从未登录' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间" width="180" />
            <el-table-column label="操作" width="150" align="center" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="openEditUser(row)">
                  <el-icon><Edit /></el-icon>
                  编辑
                </el-button>
                <el-button
                  v-if="row.username !== 'admin' && row.id !== currentUserId"
                  link
                  type="danger"
                  size="small"
                  @click="handleDeleteUser(row.id)"
                >
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="8" :xs="24" :sm="24" :md="8">
        <el-card class="cyber-card editable-panel" :class="{ 'is-active': hasEditingTarget }" shadow="never">
          <template #header>
            <div class="card-header">
              <span class="title"><el-icon><Edit /></el-icon> 用户编辑区</span>
            </div>
          </template>

          <div v-if="!hasEditingTarget" class="panel-placeholder">
            请先在左侧列表点击“编辑”
          </div>

          <el-form
            ref="editUserFormRef"
            :model="editUser"
            :rules="editUserRules"
            label-position="top"
            class="cyber-form"
            :disabled="!hasEditingTarget"
          >
            <el-form-item label="用户ID">
              <el-input :model-value="editUser.id ? String(editUser.id) : ''" disabled />
            </el-form-item>
            <el-form-item label="用户名" prop="username">
              <el-input v-model="editUser.username" />
            </el-form-item>
            <el-form-item label="角色" prop="role">
              <el-select v-model="editUser.role" style="width: 100%">
                <el-option label="普通用户" value="user" />
                <el-option label="管理员" value="admin" />
              </el-select>
            </el-form-item>
            <el-form-item label="账号状态" prop="status">
              <el-switch
                v-model="editUser.status"
                active-value="active"
                inactive-value="disabled"
                active-text="启用"
                inactive-text="停用"
                inline-prompt
              />
            </el-form-item>
            <el-form-item label="最后登录">
              <el-input :model-value="editUser.last_login || '从未登录'" disabled />
            </el-form-item>
            <el-form-item label="重置密码" prop="password">
              <el-input v-model="editUser.password" type="password" show-password placeholder="留空则不修改" />
            </el-form-item>
            <el-form-item style="margin-top: 18px">
              <el-button
                type="primary"
                color="#00e5ff"
                style="width: 100%; color: #001018; font-weight: 700"
                :loading="savingEditUser"
                :disabled="!hasEditingTarget"
                @click="handleUpdateUser"
              >
                保存修改
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>

    <!-- 新增用户对话框 -->
    <el-dialog v-model="showAddUser" title="新增用户" width="400px">
      <el-form :model="newUser" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="newUser.username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="newUser.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="newUser.role" style="width: 100%">
            <el-option label="普通用户" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddUser = false">取消</el-button>
        <el-button type="primary" @click="handleAddUser">确认</el-button>
      </template>
    </el-dialog>

  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { listUsers, register, deleteUser, getMe, updateUser } from '@/api/auth'
import { Plus, User, Delete, Edit } from '@element-plus/icons-vue'

const currentUserId = ref<number | null>(null)
const users = ref<any[]>([])
const showAddUser = ref(false)
const newUser = reactive({ username: '', password: '', role: 'user' })
const savingEditUser = ref(false)
const editUserFormRef = ref<FormInstance>()
const editUser = reactive({ id: 0, username: '', role: 'user', status: 'active', last_login: '', password: '' })
const hasEditingTarget = ref(false)

const editUserRules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
  status: [{ required: true, message: '请选择账号状态', trigger: 'change' }],
  password: [
    {
      validator: (_rule, value, callback) => {
        if (value && value.length < 6) callback(new Error('新密码至少6位'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

onMounted(async () => {
  const [u, me]: any[] = await Promise.all([listUsers(), getMe()])
  users.value = u
  currentUserId.value = me.id
})

async function handleAddUser() {
  if (!newUser.username || !newUser.password) {
    ElMessage.warning('请填写完整信息')
    return
  }
  await register(newUser)
  ElMessage.success('用户创建成功')
  showAddUser.value = false
  newUser.username = ''
  newUser.password = ''
  newUser.role = 'user'
  users.value = await listUsers() as any
}

async function handleDeleteUser(id: number) {
  await ElMessageBox.confirm('确定删除该用户？', '提示', { type: 'warning' })
  await deleteUser(id)
  ElMessage.success('用户已删除')
  users.value = await listUsers() as any
}

function openEditUser(row: any) {
  editUser.id = row.id
  editUser.username = row.username
  editUser.role = row.role
  editUser.status = row.status || 'active'
  editUser.last_login = row.last_login || ''
  editUser.password = ''
  hasEditingTarget.value = true
}

async function handleUpdateUser() {
  if (!editUserFormRef.value) return
  await editUserFormRef.value.validate()
  savingEditUser.value = true
  try {
    const payload: any = { username: editUser.username, role: editUser.role, status: editUser.status }
    if (editUser.password) payload.password = editUser.password
    const updated: any = await updateUser(editUser.id, payload)
    ElMessage.success('用户信息已更新')
    users.value = await listUsers() as any
    editUser.last_login = updated?.last_login || editUser.last_login
    editUser.id = 0
    editUser.username = ''
    editUser.role = 'user'
    editUser.status = 'active'
    editUser.last_login = ''
    editUser.password = ''
    hasEditingTarget.value = false
    editUserFormRef.value?.clearValidate()
  } finally {
    savingEditUser.value = false
  }
}
</script>

<style scoped lang="scss">
.user-management-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
}

.main-grid {
  flex: 1;
  min-height: 0;
}

.cyber-card {
  background: rgba(6, 17, 48, 0.58) !important;
  border: 1px solid rgba(0, 229, 255, 0.2) !important;
  border-radius: 8px;
  height: 100%;

  :deep(.el-card__header) {
    border-bottom: 1px solid rgba(0, 229, 255, 0.12);
    padding: 14px 16px;
  }

  :deep(.el-card__body) {
    height: calc(100% - 56px);
    display: flex;
    flex-direction: column;
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .title {
    color: #00e5ff;
    font-weight: 600;
    font-size: 15px;
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.cyber-table {
  background: transparent !important;
  --el-table-border-color: rgba(0, 229, 255, 0.1);
  --el-table-header-bg-color: rgba(0, 229, 255, 0.05);
  --el-table-tr-bg-color: transparent;
  color: rgba(255, 255, 255, 0.8);

  :deep(th.el-table__cell) {
    color: #00e5ff;
    border-bottom: 1px solid rgba(0, 229, 255, 0.3);
  }

  :deep(td.el-table__cell) {
    border-bottom: 1px dashed rgba(255, 255, 255, 0.05);
  }

  :deep(.el-table__body tr:hover > td) {
    background-color: rgba(0, 229, 255, 0.1) !important;
  }

  :deep(.el-table::before) {
    display: none;
  }
}

.cyber-form {
  padding: 8px;

  :deep(.el-form-item__label) {
    color: rgba(255, 255, 255, 0.75);
    padding-bottom: 4px;
  }

  :deep(.el-input__wrapper) {
    background-color: rgba(0, 0, 0, 0.25);
    box-shadow: 0 0 0 1px rgba(0, 229, 255, 0.28) inset;
  }

  :deep(.el-input__inner) {
    color: #fff;
  }

  :deep(.el-input__wrapper.is-focus) {
    box-shadow: 0 0 0 1px #00e5ff inset !important;
  }
}

.editable-panel {
  transition: opacity 0.25s ease, filter 0.25s ease, border-color 0.25s ease;
  opacity: 0.45;
  filter: grayscale(0.35);

  &.is-active {
    opacity: 1;
    filter: none;
    border-color: rgba(0, 229, 255, 0.45) !important;
  }
}

.panel-placeholder {
  color: rgba(255, 255, 255, 0.6);
  border: 1px dashed rgba(0, 229, 255, 0.25);
  border-radius: 8px;
  padding: 10px 12px;
  margin: 8px;
  text-align: center;
  font-size: 13px;
}

@media (max-width: 1200px) {
  .cyber-card {
    min-height: 420px;
  }
}
</style>
