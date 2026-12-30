<template>
  <div class="main-layout">
    <!-- Header -->
    <header class="layout-header">
      <div class="header-left">
        <div class="logo">
          <el-icon :size="24"><Monitor /></el-icon>
          <span class="logo-text">交通数据可视化系统</span>
        </div>
      </div>
      <nav class="header-nav">
        <el-menu
          mode="horizontal"
          :default-active="activeMenu"
          :ellipsis="false"
          class="nav-menu"
          @select="handleMenuSelect"
        >
          <el-menu-item index="/dashboard">
            <el-icon><DataBoard /></el-icon>
            <span>综合态势大屏</span>
          </el-menu-item>
          <el-sub-menu index="flow">
            <template #title>
              <el-icon><TrendCharts /></el-icon>
              <span>流量统计分析</span>
            </template>
            <el-menu-item index="/flow/multi-dimension">多维流量统计</el-menu-item>
            <el-menu-item index="/flow/region-compare">区域流量对比</el-menu-item>
            <el-menu-item index="/flow/road-health">路段健康分析</el-menu-item>
          </el-sub-menu>
          <el-sub-menu index="prediction">
            <template #title>
              <el-icon><AlarmClock /></el-icon>
              <span>智能预测中心</span>
            </template>
            <el-menu-item index="/prediction/road">路段拥堵预测</el-menu-item>
            <el-menu-item index="/prediction/heatmap">区域拥堵热力</el-menu-item>
            <el-menu-item index="/prediction/alerts">预警清单</el-menu-item>
          </el-sub-menu>
          <el-sub-menu index="od">
            <template #title>
              <el-icon><Guide /></el-icon>
              <span>路径溯源与OD</span>
            </template>
            <el-menu-item index="/od/flow">OD流向分析</el-menu-item>
            <el-menu-item index="/od/trace">路径溯源</el-menu-item>
            <el-menu-item index="/od/report">溯源报告</el-menu-item>
          </el-sub-menu>
          <el-sub-menu index="admin" v-if="userStore.role === 'admin'">
            <template #title>
              <el-icon><Setting /></el-icon>
              <span>系统管理</span>
            </template>
            <el-menu-item index="/admin/data">数据管理</el-menu-item>
            <el-menu-item index="/admin/users">用户管理</el-menu-item>
            <el-menu-item index="/admin/config">系统配置</el-menu-item>
          </el-sub-menu>
        </el-menu>
      </nav>
      <div class="header-right">
        <span class="user-info">
          <el-icon><User /></el-icon>
          {{ userStore.username }}
        </span>
        <el-button text @click="handleLogout">
          <el-icon><SwitchButton /></el-icon>
          退出
        </el-button>
      </div>
    </header>
    <!-- Content -->
    <main class="layout-content">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)

function handleMenuSelect(index: string) {
  router.push(index)
}

function handleLogout() {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped lang="scss">
.main-layout {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--bg-primary);
}

.layout-header {
  height: 56px;
  background: linear-gradient(180deg, rgba(13, 28, 61, 0.95) 0%, rgba(11, 20, 55, 0.95) 100%);
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  padding: 0 20px;
  flex-shrink: 0;
  position: relative;
  z-index: 100;

  &::after {
    content: '';
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--accent-cyan), transparent);
  }
}

.header-left {
  display: flex;
  align-items: center;
  min-width: 200px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--accent-cyan);
}

.logo-text {
  font-size: 18px;
  font-weight: 700;
  background: var(--gradient-blue);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  letter-spacing: 2px;
}

.header-nav {
  flex: 1;
  display: flex;
  justify-content: center;
}

.nav-menu {
  background: transparent !important;
  border-bottom: none !important;
  height: 56px;

  :deep(.el-menu-item),
  :deep(.el-sub-menu__title) {
    color: var(--text-secondary) !important;
    border-bottom: none !important;
    height: 56px !important;
    line-height: 56px !important;
    font-size: 14px;

    &:hover {
      color: var(--text-accent) !important;
      background: rgba(79, 172, 254, 0.1) !important;
    }

    &.is-active {
      color: var(--accent-cyan) !important;
    }
  }

  :deep(.el-sub-menu.is-active > .el-sub-menu__title) {
    color: var(--accent-cyan) !important;
  }

  :deep(.el-menu--popup) {
    background: var(--bg-secondary) !important;
    border: 1px solid var(--border-color) !important;
  }

  :deep(.el-menu--popup .el-menu-item) {
    color: var(--text-secondary) !important;

    &:hover {
      color: var(--text-accent) !important;
      background: rgba(79, 172, 254, 0.15) !important;
    }

    &.is-active {
      color: var(--accent-cyan) !important;
    }
  }
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 180px;
  justify-content: flex-end;

  .user-info {
    color: var(--text-secondary);
    font-size: 13px;
    display: flex;
    align-items: center;
    gap: 4px;
  }

  .el-button {
    color: var(--text-secondary) !important;

    &:hover {
      color: var(--accent-red) !important;
    }
  }
}

.layout-content {
  flex: 1;
  overflow: hidden;
}
</style>
