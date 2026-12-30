import request from '@/utils/request'

export const getODMatrix = (date?: string) =>
  request.get('/od/matrix', { params: { date } })

export const getRoadTrace = (roadsect_id: number, date?: string) =>
  request.get(`/od/trace/${roadsect_id}`, { params: { date } })

export const getTraceReport = (roadsect_id: number, date?: string) =>
  request.get(`/od/report/${roadsect_id}`, { params: { date } })
