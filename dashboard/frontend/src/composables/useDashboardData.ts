import { computed, ref } from 'vue'
import {
  fetchCpuAlerts,
  fetchDiskAlerts,
  fetchDiskTop10,
  fetchGranularity,
  fetchHosts,
  fetchLocations,
  fetchMetrics,
  fetchSummary,
  type Host,
  type Metric,
  type Summary,
} from '../api'

export function useDashboardData() {
  const loading = ref(true)
  const errorMsg = ref('')
  const summary = ref<Summary | null>(null)
  const allHosts = ref<Host[]>([])
  const metrics = ref<Metric[]>([])
  const locations = ref<{ location1: string; host_count: number }[]>([])
  const owners = ref<{ owner: string; host_count: number }[]>([])
  const granularityInfo = ref<Record<string, unknown> | null>(null)
  const diskTop10 = ref<Record<string, unknown>[]>([])
  const cpuAlerts = ref<Record<string, unknown>[]>([])
  const diskAlerts = ref<Record<string, unknown>[]>([])

  const selectedLocation = ref('')
  const selectedMod = ref('cpu_usage')
  const granularity = ref<'hour' | 'day'>('hour')
  const selectedHostId = ref('host001')
  const hostSearch = ref('')

  const filteredHosts = computed(() => {
    let list = selectedLocation.value
      ? allHosts.value.filter((h) => h.location1 === selectedLocation.value)
      : allHosts.value
    const q = hostSearch.value.trim().toLowerCase()
    if (q) {
      list = list.filter(
        (h) =>
          h.hostid.toLowerCase().includes(q) ||
          h.hostname.toLowerCase().includes(q) ||
          h.owner.toLowerCase().includes(q) ||
          h.location1.toLowerCase().includes(q),
      )
    }
    return list
  })

  const selectedHost = computed(
    () => allHosts.value.find((h) => h.hostid === selectedHostId.value) ?? null,
  )

  const prefMetrics = computed(() => metrics.value.filter((m) => m.type === 'pref'))

  const timeRange = computed(() => {
    if (!summary.value) return '--'
    const s = summary.value.pref_range.pref_start?.slice(0, 10)
    const e = summary.value.pref_range.pref_end?.slice(0, 10)
    return `${s} ~ ${e}`
  })

  const alertCount = computed(
    () => (cpuAlerts.value.length + diskAlerts.value.length) || summary.value?.disk_alert_count || 0,
  )

  async function init() {
    loading.value = true
    errorMsg.value = ''
    try {
      const [s, h, loc, m, g, d10, ca, da] = await Promise.all([
        fetchSummary(),
        fetchHosts(),
        fetchLocations(),
        fetchMetrics('pref'),
        fetchGranularity(),
        fetchDiskTop10(),
        fetchCpuAlerts(80),
        fetchDiskAlerts(85),
      ])
      summary.value = s
      allHosts.value = h
      locations.value = loc.locations
      owners.value = loc.owners
      metrics.value = m
      granularityInfo.value = g
      diskTop10.value = d10
      cpuAlerts.value = ca
      diskAlerts.value = da

      if (h.length && !h.find((x) => x.hostid === selectedHostId.value)) {
        selectedHostId.value = h[0].hostid
      }
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : '数据加载失败'
      errorMsg.value = `无法连接后端 API，请确认 FastAPI 已启动 (端口 8000)。详情: ${msg}`
    } finally {
      loading.value = false
    }
  }

  function selectHost(hostid: string) {
    selectedHostId.value = hostid
  }

  function cpuClass(val: number | null) {
    if (val == null) return ''
    if (val >= 80) return 'alert-high'
    if (val >= 60) return 'alert-mid'
    return 'cpu-normal'
  }

  return {
    loading,
    errorMsg,
    summary,
    allHosts,
    metrics,
    locations,
    owners,
    granularityInfo,
    diskTop10,
    cpuAlerts,
    diskAlerts,
    selectedLocation,
    selectedMod,
    granularity,
    selectedHostId,
    hostSearch,
    filteredHosts,
    selectedHost,
    prefMetrics,
    timeRange,
    alertCount,
    init,
    selectHost,
    cpuClass,
  }
}
