<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  fetchCpuAlerts,
  fetchDiskAlerts,
  fetchHosts,
  fetchLocations,
  fetchSummary,
  type Host,
  type Summary,
} from '../api'

const loading = ref(true)
const status = ref('正在连接...')
const errorMsg = ref('')
const summary = ref<Summary | null>(null)
const hosts = ref<Host[]>([])
const locations = ref<{ location1: string; host_count: number }[]>([])
const cpuAlerts = ref<Record<string, unknown>[]>([])
const diskAlerts = ref<Record<string, unknown>[]>([])
const clock = ref('')

const timeRange = computed(() => {
  if (!summary.value) return '数据加载中'
  const s = summary.value.pref_range.pref_start?.slice(0, 10)
  const e = summary.value.pref_range.pref_end?.slice(0, 10)
  return `${s} ~ ${e}`
})

const alertTotal = computed(() => cpuAlerts.value.length + diskAlerts.value.length)

const maxLocation = computed(() => {
  const counts = locations.value.map((l) => l.host_count)
  return counts.length ? Math.max(...counts) : 1
})

const hasData = computed(
  () => !!summary.value || hosts.value.length > 0 || locations.value.length > 0,
)

function updateClock() {
  clock.value = new Date().toLocaleString('zh-CN', { hour12: false })
}

function cpuClass(val: number | null) {
  if (val == null) return ''
  if (val >= 80) return 'high'
  if (val >= 60) return 'mid'
  return 'ok'
}

async function safeLoad<T>(label: string, fn: () => Promise<T>): Promise<T | null> {
  try {
    status.value = `加载${label}...`
    return await fn()
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : String(e)
    errorMsg.value = errorMsg.value
      ? `${errorMsg.value}；${label}失败`
      : `${label}失败: ${msg}`
    return null
  }
}

async function load() {
  loading.value = true
  errorMsg.value = ''
  status.value = '正在连接后端...'

  const s = await safeLoad('总览', fetchSummary)
  if (s) summary.value = s

  const h = await safeLoad('主机', fetchHosts)
  if (h) hosts.value = h

  const loc = await safeLoad('机房', fetchLocations)
  if (loc) locations.value = loc.locations ?? []

  const ca = await safeLoad('CPU告警', () => fetchCpuAlerts(80))
  if (ca) cpuAlerts.value = ca

  const da = await safeLoad('disk告警', () => fetchDiskAlerts(85))
  if (da) diskAlerts.value = da

  loading.value = false
  status.value = hasData.value ? '加载完成' : '未获取到数据'
}

onMounted(() => {
  document.documentElement.classList.add('mobile-route')
  document.body.classList.add('mobile-route')
  updateClock()
  setInterval(updateClock, 1000)
  load()
})
</script>

<template>
  <div class="m-page">
    <header class="m-head">
      <div class="m-brand">
        <span class="m-logo">🐱</span>
        <div>
          <h1>Kitty 服务器监控</h1>
          <p>{{ timeRange }}</p>
        </div>
      </div>
      <span class="m-time">{{ clock }}</span>
    </header>

    <p class="m-status-line" :class="{ err: !!errorMsg && !hasData }">
      {{ loading ? status : (errorMsg && !hasData ? errorMsg : status) }}
    </p>

    <button v-if="!loading && (!hasData || errorMsg)" class="m-btn retry" @click="load">
      重新加载
    </button>

    <section v-if="summary" class="m-kpis">
      <div class="kpi">
        <b>{{ summary.host_count }}</b>
        <span>主机</span>
      </div>
      <div class="kpi">
        <b>{{ summary.mod_count }}</b>
        <span>指标</span>
      </div>
      <div class="kpi">
        <b>{{ (summary.total_records / 1000).toFixed(1) }}k</b>
        <span>记录</span>
      </div>
      <div class="kpi warn">
        <b>{{ alertTotal }}</b>
        <span>告警</span>
      </div>
    </section>

    <section v-if="hosts.length" class="m-block">
      <h2>主机状态 ({{ hosts.length }})</h2>
      <div v-for="h in hosts" :key="h.hostid" class="host-row">
        <div class="host-main">
          <strong>{{ h.hostid }}</strong>
          <small>{{ h.location1 }} · {{ h.owner }}</small>
        </div>
        <div class="host-metrics">
          <span :class="cpuClass(h.latest_cpu)">CPU {{ h.latest_cpu ?? '-' }}%</span>
          <span>内存 {{ h.latest_mem ?? '-' }}%</span>
          <span>负载 {{ h.latest_load ?? '-' }}</span>
        </div>
      </div>
    </section>

    <section v-if="locations.length" class="m-block">
      <h2>机房分布</h2>
      <div v-for="l in locations" :key="l.location1" class="bar-row">
        <span class="bar-label">{{ l.location1 }}</span>
        <div class="bar-track">
          <div class="bar-fill" :style="{ width: `${(l.host_count / maxLocation) * 100}%` }" />
        </div>
        <span class="bar-val">{{ l.host_count }}</span>
      </div>
    </section>

    <section v-if="cpuAlerts.length" class="m-block">
      <h2>CPU 告警 ≥ 80%</h2>
      <div v-for="(a, i) in cpuAlerts.slice(0, 10)" :key="'c' + i" class="alert-row">
        <span>{{ a.hostname }}</span>
        <strong class="high">{{ a.value }}%</strong>
      </div>
    </section>

    <section v-if="diskAlerts.length" class="m-block">
      <h2>disk 告警 ≥ 85%</h2>
      <div v-for="(a, i) in diskAlerts.slice(0, 10)" :key="'d' + i" class="alert-row">
        <span>{{ a.hostname }}</span>
        <strong class="high">{{ a.value }}%</strong>
      </div>
    </section>

    <section v-if="!loading && !hasData" class="m-block empty-block">
      <h2>暂无数据</h2>
      <p>请确认电脑上已运行：</p>
      <ol>
        <li><code>start-all.bat</code>（MySQL + 后端 + 前端）</li>
        <li>隧道窗口保持开启（若用手机扫码访问）</li>
      </ol>
      <p class="tip">电脑浏览器可先访问 http://localhost:5173/mobile 测试</p>
    </section>

    <footer class="m-foot">Kitty Monitor · 移动端简版</footer>
  </div>
</template>

<style scoped>
.m-page {
  min-height: 100vh;
  min-height: 100dvh;
  width: 100%;
  background: #f0f4f8;
  color: #1a2332;
  padding: 12px 12px 24px;
  font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
  overflow: visible;
}

.m-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  background: #fff;
  border-radius: 12px;
  padding: 14px;
  margin-bottom: 10px;
  box-shadow: 0 2px 8px rgba(25, 118, 210, 0.08);
}

.m-brand { display: flex; gap: 10px; align-items: center; }
.m-logo {
  width: 40px; height: 40px; border-radius: 10px;
  background: linear-gradient(135deg, #e3f2fd, #bbdefb);
  display: flex; align-items: center; justify-content: center; font-size: 20px;
}
.m-brand h1 { font-size: 16px; font-weight: 700; margin-bottom: 2px; color: #1a2332; }
.m-brand p { font-size: 11px; color: #8b95a5; }
.m-time { font-size: 11px; color: #5f6b7a; white-space: nowrap; }

.m-status-line {
  font-size: 12px;
  color: #5f6b7a;
  text-align: center;
  margin-bottom: 10px;
  padding: 6px 10px;
  background: #fff;
  border-radius: 8px;
  word-break: break-all;
  line-height: 1.4;
}
.m-status-line.err { color: #e53935; background: #ffebee; }

.m-btn.retry {
  display: block;
  width: 100%;
  margin-bottom: 12px;
  padding: 10px;
  border: none;
  border-radius: 8px;
  background: #1976d2;
  color: #fff;
  font-size: 14px;
}

.m-kpis {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}

.kpi {
  background: #fff;
  border-radius: 10px;
  padding: 12px 6px;
  text-align: center;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.kpi b { display: block; font-size: 18px; color: #1976d2; }
.kpi span { font-size: 10px; color: #8b95a5; margin-top: 2px; display: block; }
.kpi.warn b { color: #e53935; }

.m-block {
  background: #fff;
  border-radius: 12px;
  padding: 12px 14px;
  margin-bottom: 12px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}

.m-block h2 {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 10px;
  padding-left: 8px;
  border-left: 3px solid #1976d2;
  color: #1a2332;
}

.host-row {
  padding: 10px 0;
  border-bottom: 1px solid #f0f3f7;
}
.host-row:last-child { border-bottom: none; }
.host-main strong { display: block; font-size: 14px; color: #1a2332; }
.host-main small { font-size: 11px; color: #8b95a5; }
.host-metrics {
  display: flex;
  gap: 10px;
  margin-top: 6px;
  font-size: 12px;
  color: #5f6b7a;
  flex-wrap: wrap;
}
.host-metrics .ok { color: #1976d2; font-weight: 600; }
.host-metrics .mid { color: #fb8c00; font-weight: 600; }
.host-metrics .high { color: #e53935; font-weight: 600; }

.bar-row {
  display: grid;
  grid-template-columns: 72px 1fr 28px;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
  font-size: 12px;
}
.bar-label { color: #5f6b7a; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bar-track { height: 8px; background: #eef1f5; border-radius: 4px; overflow: hidden; }
.bar-fill { height: 100%; background: linear-gradient(90deg, #42a5f5, #1976d2); border-radius: 4px; }
.bar-val { text-align: right; font-weight: 600; color: #1976d2; }

.alert-row {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px solid #f5f5f5;
  font-size: 13px;
  color: #1a2332;
}
.alert-row .high { color: #e53935; }

.empty-block p, .empty-block li {
  font-size: 13px;
  color: #5f6b7a;
  line-height: 1.6;
}
.empty-block ol { margin: 8px 0 8px 20px; }
.empty-block code {
  background: #eef4fb;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
}
.empty-block .tip { font-size: 12px; color: #1976d2; margin-top: 8px; }

.m-foot { text-align: center; font-size: 11px; color: #8b95a5; margin-top: 8px; }
</style>
