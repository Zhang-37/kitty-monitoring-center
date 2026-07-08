import axios from 'axios'

const api = axios.create({ baseURL: '/api', timeout: 15000 })

api.interceptors.response.use(
  (res) => res,
  (error) => {
    const url = error.config?.url ?? 'unknown'
    const status = error.response?.status ?? 'network'
    const detail = error.response?.data?.detail ?? error.message
    return Promise.reject(new Error(`[${status}] ${url}: ${detail}`))
  },
)

export interface Summary {
  title: string
  host_count: number
  mod_count: number
  pref_count: number
  disk_count: number
  total_records: number
  pref_range: { pref_start: string; pref_end: string }
  disk_range: { disk_start: string; disk_end: string }
  cpu_alert_threshold: number
  disk_util_alert_threshold: number
  cpu_alert_count: number
  disk_alert_count: number
}

export interface Host {
  hostid: string
  hostname: string
  owner: string
  model: string
  location1: string
  location2: string
  latest_cpu: number | null
  latest_mem: number | null
  latest_load: number | null
}

export interface Metric {
  mod: string
  type: string
  desc: string
  unit: string
  tag: string
}

export const fetchSummary = () => api.get<Summary>('/summary').then((r) => r.data)
export const fetchGranularity = () => api.get('/granularity').then((r) => r.data)
export const fetchHosts = (location?: string) =>
  api.get<Host[]>('/hosts', { params: { location } }).then((r) => r.data)
export const fetchLocations = () => api.get('/hosts/locations').then((r) => r.data)
export const fetchMetrics = (type?: string) =>
  api.get<Metric[]>('/metrics', { params: { type } }).then((r) => r.data)
export const fetchHeatmap = (mod: string, location?: string) =>
  api.get('/pref/heatmap', { params: { mod, location } }).then((r) => r.data)
export const fetchTrend = (params: Record<string, string | undefined>) =>
  api.get('/pref/trend', { params }).then((r) => r.data)
export const fetchHostMetrics = (hostid: string, mods?: string, granularity?: string) =>
  api.get(`/pref/host/${hostid}`, { params: { mods, granularity } }).then((r) => r.data)
export const fetchSparkline = (hostid: string, mod = 'cpu_usage') =>
  api.get(`/pref/sparkline/${hostid}`, { params: { mod } }).then((r) => r.data)
export const fetchDiskTop10 = () => api.get('/disk/top10').then((r) => r.data)
export const fetchDiskAlerts = (threshold = 85) =>
  api.get('/disk/alerts', { params: { threshold } }).then((r) => r.data)
export const fetchCpuAlerts = (threshold = 80) =>
  api.get('/disk/cpu-alerts', { params: { threshold } }).then((r) => r.data)

export interface MobileAccess {
  url: string
  mode: 'tunnel' | 'env' | 'lan'
  ready: boolean
  hint: string
}

export const fetchMobileAccess = () =>
  api.get<MobileAccess>('/mobile-access').then((r) => r.data)

/** 后端未重启时的兜底：读取 Vite 静态文件 tunnel-url.txt */
export async function fetchMobileAccessWithFallback(): Promise<MobileAccess> {
  try {
    return await fetchMobileAccess()
  } catch {
    try {
      const res = await fetch(`/tunnel-url.txt?t=${Date.now()}`)
      if (!res.ok) throw new Error('no file')
      const url = (await res.text()).trim()
      if (url) {
        return {
          url,
          mode: 'tunnel',
          ready: true,
          hint: '公网隧道已就绪，手机可用流量扫码访问',
        }
      }
    } catch {
      /* fall through */
    }
    throw new Error('mobile-access unavailable')
  }
}
