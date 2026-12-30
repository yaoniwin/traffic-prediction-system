type AMapLoadOptions = {
  key: string
  version?: string
  plugins?: string[]
}

let amapLoadPromise: Promise<any> | null = null

function buildJsApiUrl(options: AMapLoadOptions): string {
  const version = options.version || '2.0'
  const plugins = Array.from(new Set(['AMap.Scale', 'AMap.ToolBar', 'AMap.HeatMap', ...(options.plugins || [])])).join(',')
  const params = new URLSearchParams({
    v: version,
    key: options.key,
    plugin: plugins,
  })
  return `https://webapi.amap.com/maps?${params.toString()}`
}

export function loadAmapSdk(options: AMapLoadOptions): Promise<any> {
  if (!options.key) {
    return Promise.reject(new Error('缺少高德地图 Key'))
  }

  if ((window as any).AMap) {
    return Promise.resolve((window as any).AMap)
  }

  if (amapLoadPromise) {
    return amapLoadPromise
  }

  amapLoadPromise = new Promise((resolve, reject) => {
    ;(window as any)._AMapSecurityConfig = {
      serviceHost: window.location.origin + '/_AMapService',
    }

    const script = document.createElement('script')
    script.src = buildJsApiUrl(options)
    script.async = true
    script.onerror = () => {
      reject(new Error('高德地图 SDK 加载失败，请检查 Key、安全密钥和网络'))
    }
    script.onload = () => {
      if ((window as any).AMap) {
        resolve((window as any).AMap)
      } else {
        reject(new Error('高德地图 SDK 加载异常'))
      }
    }
    document.head.appendChild(script)
  })

  return amapLoadPromise
}
