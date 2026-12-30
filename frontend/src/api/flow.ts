import request from '@/utils/request'

export const getMultiDimensionFlow = (date?: string) =>
  request.get('/flow/multi-dimension', { params: { date } })

export const getRegionCompare = (date?: string, metric?: string, compare_dates?: string) =>
  request.get('/flow/region-compare', { params: { date, metric, compare_dates } })

export const getRoadHealth = (date?: string, district?: string, road_type?: number) =>
  request.get('/flow/road-health', { params: { date, district, road_type } })
