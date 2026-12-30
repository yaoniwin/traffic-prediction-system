import { defineConfig, loadEnv, type ProxyOptions } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig(({ mode }) => {
  const { AMAP_SECURITY_CODE } = loadEnv(mode, '.', 'AMAP_')
  const proxy: Record<string, ProxyOptions> = {
    '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
  }
  if (AMAP_SECURITY_CODE) {
    const amapProxy = (target: string): ProxyOptions => ({
      target,
      changeOrigin: true,
      rewrite(path) {
        const url = new URL(path, target)
        url.searchParams.set('jscode', AMAP_SECURITY_CODE)
        return url.pathname.slice('/_AMapService'.length) + url.search
      },
      configure(server) {
        server.on('proxyReq', req => {
          req.removeHeader('cookie')
          req.removeHeader('authorization')
        })
      },
    })
    proxy['/_AMapService/v4/map/styles'] = amapProxy('https://webapi.amap.com')
    proxy['/_AMapService/'] = amapProxy('https://restapi.amap.com')
  }
  return {
    plugins: [vue()],
    server: { port: 3000, proxy },
    resolve: { alias: { '@': '/src' } },
  }
})
