import request from '@/utils/request'

export const getStats = () => request.get('/admin/stats')

export const queryRoads = (params: any) => request.get('/admin/roads', { params })

export const updateRoad = (roadsectId: number, data: any) => request.put(`/admin/roads/${roadsectId}`, data)

export const deleteRoad = (roadsectId: number) => request.delete(`/admin/roads/${roadsectId}`)

export const querySpeeds = (params: any) => request.get('/admin/speeds', { params })

export const getConfig = () => request.get('/admin/config')

export const updateConfig = (data: any) => request.put('/admin/config', data)

export const getDistricts = () => request.get('/admin/districts')

export const getDataQuality = () => request.get('/admin/data-quality')
