import request from '@/utils/request'

export const login = (data: { username: string; password: string }) =>
  request.post('/auth/login', data)

export const register = (data: { username: string; password: string; role?: string }) =>
  request.post('/auth/register', data)

export const getMe = () => request.get('/auth/me')

export const changePassword = (data: { old_password: string; new_password: string }) =>
  request.put('/auth/password', data)

export const listUsers = () => request.get('/auth/users')

export const deleteUser = (id: number) => request.delete(`/auth/users/${id}`)

export const updateUser = (id: number, data: { username: string; role: string; status: string; password?: string }) =>
  request.put(`/auth/users/${id}`, data)
