<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import {
  fetchCpuAlerts,
  fetchDiskAlerts,
  fetchDiskTop10,
  fetchGranularity,
  fetchHeatmap,
  fetchHostMetrics,
  fetchHosts,
  fetchLocations,
  fetchMetrics,
  fetchSparkline,
  fetchSummary,
  fetchTrend,
  type Host,
  type Metric,
  type Summary,
} from '../api'
import { useCarousel, useScale } from '../composables/useDashboard'
import { axisCommon, FONT, gridWithLegend, legendBottom, lineSeries, palette, tooltipAxis } from '../utils/chartTheme'
import MobileQrPanel from '../components/MobileQrPanel.vue'

const { scale, offsetX, offsetY, designWidth, designHeight } = useScale()
const showQr = ref(false)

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
const carouselPlaying = ref(true)

const heatmapRef = ref<HTMLDivElement>()
const trendRef = ref<HTMLDivElement>()
const detailRef = ref<HTMLDivElement>()
const locationRef = ref<HTMLDivElement>()
const ownerRef = ref<HTMLDivElement>()
const diskTopRef = ref<HTMLDivElement>()

const charts: Record<string, echarts.ECharts | null> = {
  heatmap: null, trend: null, detail: null, location: null, owner: null, diskTop: null,
}
const sparklines = ref<Record<string, number[]>>({})

const filteredHosts = computed(() =>
  selectedLocation.value
    ? allHosts.value.filter((h) => h.location1 === selectedLocation.value)
    : allHosts.value,
)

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

const clock = ref('')
const updateClock = () => {
  clock.value = new Date().toLocaleString('zh-CN', { hour12: false })
}

const { current: carouselHost, toggle: toggleCarousel, playing } = useCarousel(
  () => filteredHosts.value,
  8000,
)

watch(playing, (v) => { carouselPlaying.value = v })
watch(carouselHost, (h) => {
  if (h && carouselPlaying.value) selectedHostId.value = h.hostid
})

function initChart(key: string, el: HTMLDivElement | undefined) {
  if (!el) return null
  if (charts[key]) charts[key]?.dispose()
  charts[key] = echarts.init(el)
  return charts[key]
}

function resizeAllCharts() {
  requestAnimationFrame(() => {
    Object.values(charts).forEach((c) => c?.resize())
  })
}

async function loadSparklines() {
  const map: Record<string, number[]> = {}
  await Promise.all(
    filteredHosts.value.map(async (host) => {
      const data = await fetchSparkline(host.hostid)
      map[host.hostid] = data.values
    }),
  )
  sparklines.value = map
}

async function renderHeatmap() {
  const chart = initChart('heatmap', heatmapRef.value)
  if (!chart) return
  const data = await fetchHeatmap(selectedMod.value, selectedLocation.value || undefined)
  const flat: [number, number, number | null][] = []
  data.data.forEach((row: number[], yi: number) => {
    row.forEach((val: number, xi: number) => flat.push([xi, yi, val]))
  })

  chart.setOption({
    tooltip: {
      position: 'top',
      backgroundColor: 'rgba(255,255,255,0.96)',
      borderColor: '#e0e0e0',
      formatter: (p: { value: number[] }) => {
        const [xi, yi, val] = p.value
        return `<b>${data.hosts[yi]}</b><br/>${data.hours[xi]}<br/>值: <span style="color:#1976D2">${val}%</span>`
      },
    },
    grid: { left: 160, right: 28, top: 20, bottom: 80 },
    xAxis: {
      type: 'category', data: data.hours, splitArea: { show: false },
      axisLine: axisCommon.axisLine,
      splitLine: axisCommon.splitLine,
      axisLabel: { rotate: 40, fontSize: FONT.sm, color: '#666' },
    },
    yAxis: {
      type: 'category', data: data.hosts,
      axisLine: axisCommon.axisLine,
      splitLine: axisCommon.splitLine,
      axisLabel: { fontSize: FONT.axis, color: '#444', width: 140, overflow: 'truncate' },
    },
    visualMap: {
      min: 0, max: 100, calculable: true, orient: 'horizontal',
      left: 'center', bottom: 8, itemWidth: 16, itemHeight: 120,
      inRange: { color: ['#e3f2fd', '#90caf9', '#42a5f5', '#fb8c00', '#e53935'] },
      textStyle: { color: '#666', fontSize: FONT.sm },
    },
    series: [{
      type: 'heatmap', data: flat,
      emphasis: { itemStyle: { shadowBlur: 8, shadowColor: 'rgba(0,0,0,.2)' } },
      progressive: 1000,
    }],
  }, true)

  chart.off('click')
  chart.on('click', (params) => {
    const val = params.value as number[]
    if (val?.length >= 2 && data.hostids[val[1]]) {
      selectHost(data.hostids[val[1]])
    }
  })
}

async function renderTrend() {
  const chart = initChart('trend', trendRef.value)
  if (!chart) return
  const hostIds = filteredHosts.value.slice(0, 5).map((h) => h.hostid).join(',')
  const data = await fetchTrend({
    mod: selectedMod.value,
    granularity: granularity.value,
    hosts: hostIds,
    location: selectedLocation.value || undefined,
  })

  chart.setOption({
    color: palette,
    tooltip: tooltipAxis(),
    legend: legendBottom(),
    grid: gridWithLegend,
    xAxis: { type: 'category', data: data.times, boundaryGap: false, ...axisCommon },
    yAxis: { type: 'value', name: '%', nameGap: 12, ...axisCommon },
    series: data.series.map((s: { hostname: string; data: number[] }, i: number) =>
      lineSeries(s.hostname.split('.')[0], s.data, i),
    ),
  }, true)
}

async function renderDetail() {
  const chart = initChart('detail', detailRef.value)
  if (!chart || !selectedHostId.value) return
  const data = await fetchHostMetrics(
    selectedHostId.value,
    'cpu_usage,mem_used,net_in,load1',
    granularity.value,
  )

  chart.setOption({
    color: palette,
    tooltip: tooltipAxis(),
    legend: legendBottom(),
    grid: gridWithLegend,
    xAxis: {
      type: 'category',
      data: data.metrics[0]?.times ?? [],
      boundaryGap: false,
      ...axisCommon,
    },
    yAxis: { type: 'value', nameGap: 12, ...axisCommon },
    series: data.metrics.map(
      (m: { desc: string; values: number[]; unit: string }, i: number) =>
        lineSeries(`${m.desc}(${m.unit || '-'})`, m.values, i),
    ),
  }, true)
}

function renderLocationChart() {
  const chart = initChart('location', locationRef.value)
  if (!chart) return
  chart.setOption({
    color: palette,
    tooltip: { trigger: 'item', formatter: '{b}: {c}台 ({d}%)' },
    series: [{
      type: 'pie',
      radius: ['40%', '66%'],
      center: ['50%', '54%'],
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      label: { fontSize: FONT.md, color: '#444', lineHeight: 20 },
      labelLine: { length: 12, length2: 10 },
      data: locations.value.map((l) => ({ name: l.location1, value: l.host_count })),
    }],
  }, true)
}

function renderOwnerChart() {
  const chart = initChart('owner', ownerRef.value)
  if (!chart) return
  chart.setOption({
    color: [palette[0]],
    tooltip: { trigger: 'axis' },
    grid: { left: 88, right: 20, top: 12, bottom: 28 },
    xAxis: { type: 'value', ...axisCommon },
    yAxis: {
      type: 'category',
      data: owners.value.map((o) => o.owner),
      axisLine: axisCommon.axisLine,
      splitLine: axisCommon.splitLine,
      axisLabel: { fontSize: FONT.axis, color: '#555' },
    },
    series: [{
      type: 'bar',
      data: owners.value.map((o) => o.host_count),
      barWidth: 16,
      itemStyle: {
        borderRadius: [0, 6, 6, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: '#42a5f5' },
          { offset: 1, color: '#1976d2' },
        ]),
      },
    }],
  }, true)
}

function renderDiskTop() {
  const chart = initChart('diskTop', diskTopRef.value)
  if (!chart) return
  const names = diskTop10.value.map(
    (d) => `${String(d.hostname).split('.')[0]}`,
  )
  chart.setOption({
    color: [palette[1]],
    tooltip: { trigger: 'axis' },
    grid: { left: 52, right: 16, top: 12, bottom: 56 },
    xAxis: {
      type: 'category', data: names,
      axisLine: axisCommon.axisLine,
      splitLine: axisCommon.splitLine,
      axisLabel: { rotate: 35, fontSize: FONT.sm, color: '#666', interval: 0 },
    },
    yAxis: {
      type: 'value',
      name: '采样',
      axisLine: axisCommon.axisLine,
      axisLabel: axisCommon.axisLabel,
      nameTextStyle: { fontSize: FONT.md, color: '#666' },
      splitLine: axisCommon.splitLine,
    },
    series: [{
      type: 'bar',
      data: diskTop10.value.map((d) => d.total_samples),
      barWidth: 20,
      itemStyle: {
        borderRadius: [6, 6, 0, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#26c6da' },
          { offset: 1, color: '#00838f' },
        ]),
      },
    }],
  }, true)
}

async function refreshCharts() {
  await nextTick()
  await Promise.all([renderHeatmap(), renderTrend(), renderDetail()])
  await loadSparklines()
  resizeAllCharts()
}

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

    await nextTick()
    renderLocationChart()
    renderOwnerChart()
    renderDiskTop()
    await refreshCharts()
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : '数据加载失败'
    errorMsg.value = `无法连接后端 API，请确认 FastAPI 已启动 (端口 8000)。详情: ${msg}`
  } finally {
    loading.value = false
  }
}

watch([selectedLocation, selectedMod, granularity], refreshCharts)
watch(selectedHostId, () => renderDetail().then(resizeAllCharts))

onMounted(() => {
  updateClock()
  setInterval(updateClock, 1000)
  init()
  window.addEventListener('resize', resizeAllCharts)
})

function selectHost(hostid: string) {
  carouselPlaying.value = false
  selectedHostId.value = hostid
}

function cpuClass(val: number | null) {
  if (val == null) return ''
  if (val >= 80) return 'alert-high'
  if (val >= 60) return 'alert-mid'
  return 'cpu-normal'
}
</script>

<template>
  <div class="screen-wrapper">
    <!-- 加载 -->
    <div v-if="loading" class="overlay">
      <div class="loader" />
      <p>正在加载监控数据...</p>
    </div>

    <!-- 错误 -->
    <div v-if="errorMsg && !loading" class="overlay error-overlay">
      <div class="error-box">
        <div class="error-icon">!</div>
        <h3>数据加载失败</h3>
        <p>{{ errorMsg }}</p>
        <button class="btn active" @click="init">重新加载</button>
      </div>
    </div>

    <div
      class="screen"
      :class="{ dimmed: loading || !!errorMsg }"
      :style="{
        width: designWidth + 'px',
        height: designHeight + 'px',
        transform: `translate(${offsetX}px, ${offsetY}px) scale(${scale})`,
      }"
    >
      <header class="header">
        <div class="header-left">
          <div class="logo">🐱</div>
          <div>
            <h1>Kitty 服务器监控中心</h1>
            <p class="subtitle">Server Monitoring Dashboard · MySQL</p>
          </div>
        </div>
        <div class="header-meta">
          <span class="meta-chip">📅 {{ timeRange }}</span>
          <button class="btn carousel-btn" :class="{ active: playing }" @click="toggleCarousel">
            {{ playing ? '▶ 轮播中' : '⏸ 已暂停' }}
          </button>
          <button class="btn mobile-link-btn" title="手机扫码访问" @click="showQr = true">📱 扫码</button>
          <span class="meta-chip clock">🕐 {{ clock }}</span>
        </div>
      </header>

      <main class="main-grid">
        <aside class="left-col">
          <section class="card kpi-section">
            <div v-if="summary" class="kpi-grid">
              <div class="kpi-card blue">
                <div class="kpi-icon">🖥</div>
                <div class="kpi-value">{{ summary.host_count }}</div>
                <div class="kpi-label">监控主机</div>
              </div>
              <div class="kpi-card cyan">
                <div class="kpi-icon">📊</div>
                <div class="kpi-value">{{ summary.mod_count }}</div>
                <div class="kpi-label">监控指标</div>
              </div>
              <div class="kpi-card green">
                <div class="kpi-icon">📁</div>
                <div class="kpi-value">{{ (summary.total_records / 1000).toFixed(1) }}k</div>
                <div class="kpi-label">时序记录</div>
              </div>
              <div class="kpi-card red">
                <div class="kpi-icon">⚠</div>
                <div class="kpi-value alert-high">{{ summary.disk_alert_count }}</div>
                <div class="kpi-label">disk 告警</div>
              </div>
            </div>
          </section>

          <section class="card">
            <div class="card-title">筛选控制</div>
            <div class="card-body filters">
              <div class="filter-item">
                <label>机房</label>
                <select v-model="selectedLocation">
                  <option value="">全部机房</option>
                  <option v-for="l in locations" :key="l.location1" :value="l.location1">
                    {{ l.location1 }} ({{ l.host_count }}台)
                  </option>
                </select>
              </div>
              <div class="filter-item">
                <label>指标</label>
                <select v-model="selectedMod">
                  <option v-for="m in prefMetrics" :key="m.mod" :value="m.mod">{{ m.desc }}</option>
                </select>
              </div>
              <div class="filter-item">
                <label>粒度</label>
                <div class="btn-group">
                  <button class="btn" :class="{ active: granularity === 'hour' }" @click="granularity = 'hour'">小时</button>
                  <button class="btn" :class="{ active: granularity === 'day' }" @click="granularity = 'day'">天</button>
                </div>
              </div>
              <div class="filter-item">
                <label>主机</label>
                <select v-model="selectedHostId">
                  <option v-for="h in filteredHosts" :key="h.hostid" :value="h.hostid">
                    {{ h.hostid }} · {{ h.location1 }}
                  </option>
                </select>
              </div>
            </div>
          </section>

          <section class="card">
            <div class="card-title">数据说明</div>
            <div class="card-body note" v-if="granularityInfo">
              <p>{{ (granularityInfo.pref_tsar as {description:string}).description }}</p>
              <p>{{ (granularityInfo.disk_tsar as {description:string}).description }}</p>
            </div>
          </section>
        </aside>

        <section class="center-col">
          <div class="card chart-panel">
            <div class="card-title">CPU 热力图 <span class="hint">点击格子联动主机</span></div>
            <div ref="heatmapRef" class="chart-box heatmap-box" />
          </div>
          <div class="card chart-panel">
            <div class="card-title">多主机趋势对比</div>
            <div ref="trendRef" class="chart-box trend-box" />
          </div>
          <div class="card chart-panel">
            <div class="card-title">
              单主机详情
              <span class="host-badge" v-if="selectedHost">
                {{ selectedHost.hostname }} · {{ selectedHost.owner }}
              </span>
            </div>
            <div ref="detailRef" class="chart-box detail-box" />
          </div>
        </section>

        <aside class="right-col">
          <div class="card chart-panel-sm">
            <div class="card-title">机房分布</div>
            <div ref="locationRef" class="chart-box sm-box" />
          </div>
          <div class="card chart-panel-sm">
            <div class="card-title">负责人统计</div>
            <div ref="ownerRef" class="chart-box sm-box" />
          </div>
          <div class="card chart-panel-sm">
            <div class="card-title">disk TOP10</div>
            <div ref="diskTopRef" class="chart-box sm-box" />
          </div>
          <div class="card alerts-panel">
            <div class="card-title">告警列表</div>
            <div class="card-body alerts-body">
              <div class="alert-section">
                <span class="alert-tag cpu-tag">CPU ≥ 80%</span>
                <div v-if="!cpuAlerts.length" class="empty">暂无 CPU 告警</div>
                <div
                  v-for="(a, i) in cpuAlerts.slice(0, 5)" :key="'c'+i"
                  class="alert-item" @click="selectHost(String(a.hostid))"
                >
                  <span class="alert-host">{{ a.hostname }}</span>
                  <span class="alert-val alert-high">{{ a.value }}%</span>
                  <span class="alert-time">{{ a.time_label }}</span>
                </div>
              </div>
              <div class="alert-section">
                <span class="alert-tag disk-tag">disk ≥ 85%</span>
                <div
                  v-for="(a, i) in diskAlerts.slice(0, 5)" :key="'d'+i"
                  class="alert-item" @click="selectHost(String(a.hostid))"
                >
                  <span class="alert-host">{{ a.hostname }}</span>
                  <span class="alert-val alert-high">{{ a.value }}%</span>
                  <span class="alert-time">{{ a.mod }}</span>
                </div>
              </div>
            </div>
          </div>
        </aside>
      </main>

      <footer class="footer card">
        <div class="footer-title">主机概览 · {{ filteredHosts.length }} 台</div>
        <div class="host-scroll">
          <div
            v-for="h in filteredHosts" :key="h.hostid"
            class="host-chip" :class="{ active: h.hostid === selectedHostId }"
            @click="selectHost(h.hostid)"
          >
            <div class="chip-info">
              <strong>{{ h.hostid }}</strong>
              <span>{{ h.location1 }} · {{ h.owner }}</span>
            </div>
            <div class="chip-cpu" :class="cpuClass(h.latest_cpu)">{{ h.latest_cpu ?? '-' }}%</div>
            <svg v-if="sparklines[h.hostid]?.length" class="spark" viewBox="0 0 64 24">
              <polyline
                fill="none" stroke="#1976D2" stroke-width="2" stroke-linecap="round"
                :points="sparklines[h.hostid].map((v, i) => {
                  const arr = sparklines[h.hostid]
                  const max = Math.max(...arr, 1)
                  const x = (i / Math.max(arr.length - 1, 1)) * 62 + 1
                  const y = 22 - (v / max) * 18
                  return `${x},${y}`
                }).join(' ')"
              />
            </svg>
          </div>
        </div>
      </footer>
    </div>

    <MobileQrPanel v-model:open="showQr" />
  </div>
</template>

<style scoped>
.screen-wrapper {
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background: linear-gradient(135deg, #eef4fb 0%, #f5f8fc 50%, #e8f0fe 100%);
  position: relative;
}

.overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(238, 244, 251, 0.85);
  backdrop-filter: blur(4px);
  gap: 16px;
  color: var(--text-sub);
}

.loader {
  width: 48px;
  height: 48px;
  border: 4px solid #e3eaf3;
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.error-box {
  background: #fff;
  padding: 32px 40px;
  border-radius: 16px;
  box-shadow: var(--shadow-md);
  text-align: center;
  max-width: 480px;
}

.error-icon {
  width: 48px;
  height: 48px;
  background: #ffebee;
  color: var(--alert-high);
  border-radius: 50%;
  font-size: 24px;
  font-weight: 700;
  line-height: 48px;
  margin: 0 auto 16px;
}

.error-box h3 { margin-bottom: 8px; }
.error-box p { color: var(--text-sub); font-size: 13px; margin-bottom: 20px; line-height: 1.6; }

.screen {
  transform-origin: top left;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  animation: fadeIn 0.5s ease;
}

.screen.dimmed { opacity: 0.3; pointer-events: none; }

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 28px;
  background: linear-gradient(135deg, #fff 0%, #f8fbff 100%);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-md);
  border-bottom: 3px solid transparent;
  border-image: linear-gradient(90deg, var(--primary), var(--accent)) 1;
}

.header-left { display: flex; align-items: center; gap: 16px; }

.logo {
  width: 52px;
  height: 52px;
  background: linear-gradient(135deg, #e3f2fd, #bbdefb);
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  box-shadow: var(--shadow-sm);
}

.header h1 {
  font-size: 32px;
  font-weight: 700;
  color: var(--text-main);
  letter-spacing: 0.5px;
}

.subtitle { font-size: 14px; color: var(--text-muted); margin-top: 4px; }

.header-meta { display: flex; align-items: center; gap: 14px; }

.meta-chip {
  background: #f0f6ff;
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 15px;
  color: var(--text-sub);
  border: 1px solid #dce8f7;
}

.carousel-btn { min-width: 100px; }
.mobile-link-btn { min-width: 72px; padding: 8px 14px; }

.main-grid {
  flex: 1;
  display: grid;
  grid-template-columns: 360px 1fr 360px;
  gap: 14px;
  min-height: 0;
}

.left-col, .center-col, .right-col {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-height: 0;
}

.kpi-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  padding: 16px;
}

.kpi-card {
  padding: 14px;
  border-radius: 10px;
  text-align: center;
  position: relative;
  overflow: hidden;
}

.kpi-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 3px;
}

.kpi-card.blue::before { background: var(--primary); }
.kpi-card.cyan::before { background: var(--accent); }
.kpi-card.green::before { background: var(--success); }
.kpi-card.red::before { background: var(--alert-high); }

.kpi-card.blue { background: linear-gradient(180deg, #f0f7ff, #fff); }
.kpi-card.cyan { background: linear-gradient(180deg, #e0f7fa, #fff); }
.kpi-card.green { background: linear-gradient(180deg, #e8f5e9, #fff); }
.kpi-card.red { background: linear-gradient(180deg, #ffebee, #fff); }

.kpi-icon { font-size: 24px; margin-bottom: 6px; }

.filters { display: flex; flex-direction: column; gap: 12px; }

.filter-item label {
  display: block;
  font-size: 14px;
  color: var(--text-muted);
  margin-bottom: 6px;
}

.filter-item select { width: 100%; }

.btn-group { display: flex; gap: 8px; }

.hint { font-size: 14px; color: var(--text-muted); font-weight: 400; margin-left: 10px; }

.host-badge {
  margin-left: auto;
  font-size: 14px;
  font-weight: 500;
  color: var(--primary);
  background: #e3f2fd;
  padding: 6px 14px;
  border-radius: 12px;
}

.heatmap-box { height: 420px; }
.trend-box { height: 300px; }
.detail-box { height: 280px; }
.sm-box { height: 200px; }

.alerts-body { max-height: 240px; overflow-y: auto; }

.alert-section { margin-bottom: 12px; }

.alert-tag {
  display: inline-block;
  font-size: 13px;
  padding: 4px 10px;
  border-radius: 4px;
  margin-bottom: 8px;
}

.cpu-tag { background: #fff3e0; color: #e65100; }
.disk-tag { background: #fce4ec; color: #c62828; }

.alert-item {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 2px 8px;
  padding: 8px 10px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
  border-bottom: 1px solid #f5f5f5;
}

.alert-item:hover { background: #f0f7ff; }

.alert-host { font-size: 15px; font-weight: 600; grid-column: 1; }
.alert-val { font-size: 16px; font-weight: 700; grid-column: 2; grid-row: 1 / 3; align-self: center; }
.alert-time { font-size: 13px; color: var(--text-muted); grid-column: 1; }

.empty { font-size: 14px; color: var(--text-muted); padding: 8px; font-style: italic; }

.footer { padding: 12px 18px 14px; }

.footer-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-sub);
  margin-bottom: 12px;
}

.host-scroll {
  display: flex;
  gap: 10px;
  overflow-x: auto;
  padding-bottom: 4px;
}

.host-scroll::-webkit-scrollbar { height: 5px; }
.host-scroll::-webkit-scrollbar-thumb { background: #c5d5e8; border-radius: 3px; }

.host-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: #fafbfd;
  cursor: pointer;
  min-width: 200px;
  flex-shrink: 0;
  transition: all 0.2s;
}

.host-chip:hover { border-color: var(--primary-light); transform: translateY(-2px); box-shadow: var(--shadow-sm); }

.host-chip.active {
  border-color: var(--primary);
  background: linear-gradient(135deg, #e3f2fd, #f0f7ff);
  box-shadow: 0 4px 12px rgba(25, 118, 210, 0.15);
}

.chip-info { display: flex; flex-direction: column; gap: 2px; }
.chip-info strong { font-size: 15px; }
.chip-info span { font-size: 13px; color: var(--text-muted); }

.chip-cpu { font-size: 20px; font-weight: 700; min-width: 56px; text-align: right; }
.chip-cpu.cpu-normal { color: var(--primary); }

.spark { width: 64px; height: 24px; flex-shrink: 0; }
</style>
