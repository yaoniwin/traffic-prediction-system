import request from '@/utils/request'

export const getPredictionOverview = () =>
  request.get('/prediction/overview')

export const getRoadPrediction = (roadsect_id: number, date?: string) =>
  request.get(`/prediction/road/${roadsect_id}`, { params: { date } })

export const getDemoRoads = () =>
  request.get('/prediction/demo-roads')

export const getDemoDates = () =>
  request.get('/prediction/demo-dates')

export const getPredictionHeatmap = (date?: string, period?: number) =>
  request.get('/prediction/heatmap', { params: { date, period } })

export const getPredictionAlerts = (date?: string, level?: string, district?: string) =>
  request.get('/prediction/alerts', { params: { date, level, district } })
