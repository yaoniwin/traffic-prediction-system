import request from '@/utils/request'

export const getKpi = (date?: string) =>
  request.get('/dashboard/kpi', { params: { date } })

export const getDistrictRanking = (date?: string) =>
  request.get('/dashboard/district-ranking', { params: { date } })

export const getHighPressureRoads = (date?: string, limit?: number) =>
  request.get('/dashboard/high-pressure-roads', { params: { date, limit } })

export const getAlerts = (date?: string) =>
  request.get('/dashboard/alerts', { params: { date } })

export const getFlowDistribution = (date?: string, dimension?: string) =>
  request.get('/dashboard/flow-distribution', { params: { date, dimension } })

export const getHealth = (date?: string) =>
  request.get('/dashboard/health', { params: { date } })

export const getAvailableDates = () =>
  request.get('/dashboard/dates')

export const getHourlySpeeds = (date: string) =>
  request.get('/dashboard/hourly-speeds', { params: { date } })
