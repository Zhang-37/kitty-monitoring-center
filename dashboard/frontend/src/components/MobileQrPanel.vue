<script setup lang="ts">
import QRCode from 'qrcode'
import { onUnmounted, ref, watch } from 'vue'
import { fetchMobileAccessWithFallback, type MobileAccess } from '../api'

const open = defineModel<boolean>('open', { default: false })

const info = ref<MobileAccess | null>(null)
const qrDataUrl = ref('')
const loading = ref(false)
const errorMsg = ref('')
let pollTimer: ReturnType<typeof setInterval> | null = null

async function refresh() {
  loading.value = true
  errorMsg.value = ''
  try {
    const data = await fetchMobileAccessWithFallback()
    info.value = data
    if (!data.url) throw new Error('empty url')
    qrDataUrl.value = await QRCode.toDataURL(data.url, {
      width: 220,
      margin: 2,
      color: { dark: '#1565c0', light: '#ffffff' },
    })
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : 'unknown'
    errorMsg.value = msg.includes('unavailable')
      ? '无法获取访问地址。请先运行 start-tunnel.bat，或重启 Kitty-API 后端后点刷新。'
      : '二维码生成失败，请点刷新重试。'
    if (!info.value) {
      info.value = {
        url: '',
        mode: 'lan',
        ready: false,
        hint: errorMsg.value,
      }
    }
    qrDataUrl.value = ''
  } finally {
    loading.value = false
  }
}

function startPoll() {
  stopPoll()
  pollTimer = setInterval(() => {
    if (open.value) refresh()
  }, 3000)
}

function stopPoll() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

watch(open, (v) => {
  if (v) {
    refresh()
    startPoll()
  } else {
    stopPoll()
  }
})

onUnmounted(stopPoll)

function close() {
  open.value = false
}

const modeLabel = () => {
  if (!info.value) return ''
  if (info.value.mode === 'tunnel') return '公网隧道'
  if (info.value.mode === 'env') return '公网地址'
  return '局域网'
}
</script>

<template>
  <Teleport to="body">
    <div v-if="open" class="qr-overlay" @click.self="close">
      <div class="qr-panel card">
        <button class="qr-close" aria-label="关闭" @click="close">×</button>

        <div class="qr-header">
          <span class="qr-logo">📱</span>
          <div>
            <h2>手机扫码访问</h2>
            <p>无需同一 WiFi，手机用流量即可打开移动端</p>
            <p v-if="info?.url?.includes('loca.lt')" class="qr-warn">
              当前为 localtunnel：手机首次打开需输入页面显示的 IP 并点 Continue
            </p>
            <p v-else-if="info?.url?.includes('trycloudflare.com')" class="qr-ok">
              请确保 start-tunnel.bat 窗口保持运行，并等到出现 Registered tunnel connection 后再扫码
            </p>
          </div>
        </div>

        <div class="qr-body">
          <div v-if="loading && !qrDataUrl" class="qr-loading">
            <div class="loader" />
            <p>生成二维码...</p>
          </div>

          <img v-else-if="qrDataUrl" :src="qrDataUrl" alt="手机访问二维码" class="qr-image" />

          <div v-else class="qr-empty">
            <p>{{ errorMsg || '二维码未生成' }}</p>
          </div>

          <div v-if="info" class="qr-meta">
            <span class="mode-tag" :class="{ ok: info.ready }">{{ modeLabel() }}</span>
            <p class="qr-url">{{ info.url || '暂无地址' }}</p>
            <p class="qr-hint">{{ info.hint }}</p>
          </div>

          <div v-if="info && !info.ready" class="qr-steps">
            <p class="steps-title">开启公网隧道</p>
            <ol>
              <li>保持 <code>start-all.bat</code> 正在运行</li>
              <li>另开终端，运行 <code>start-tunnel.bat</code></li>
              <li>看到 Public URL ready 后，点下方「刷新二维码」</li>
            </ol>
          </div>

          <div class="qr-actions">
            <button class="btn" @click="refresh">刷新二维码</button>
            <a v-if="info?.url" class="btn active" :href="info.url" target="_blank" rel="noopener">
              预览移动端
            </a>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.qr-overlay {
  position: fixed;
  inset: 0;
  z-index: 10000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(26, 35, 50, 0.45);
  backdrop-filter: blur(4px);
  animation: fadeIn 0.2s ease;
}

.qr-panel {
  position: relative;
  width: min(420px, 92vw);
  padding: 24px;
  animation: fadeIn 0.25s ease;
  z-index: 10001;
}

.qr-close {
  position: absolute;
  top: 12px;
  right: 14px;
  width: 32px;
  height: 32px;
  border: none;
  background: #f0f4f8;
  border-radius: 8px;
  font-size: 22px;
  line-height: 1;
  color: var(--text-sub);
  cursor: pointer;
}

.qr-header {
  display: flex;
  gap: 14px;
  align-items: center;
  margin-bottom: 20px;
  padding-right: 28px;
}

.qr-logo {
  width: 48px;
  height: 48px;
  background: linear-gradient(135deg, #e3f2fd, #bbdefb);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.qr-header h2 {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 4px;
}

.qr-header p {
  font-size: 13px;
  color: var(--text-muted);
}

.qr-warn {
  margin-top: 6px;
  font-size: 12px;
  color: #e65100;
  background: #fff3e0;
  padding: 6px 10px;
  border-radius: 8px;
  line-height: 1.4;
}

.qr-ok {
  margin-top: 6px;
  font-size: 12px;
  color: #2e7d32;
  background: #e8f5e9;
  padding: 6px 10px;
  border-radius: 8px;
  line-height: 1.4;
}

.qr-body {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14px;
}

.qr-loading,
.qr-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 32px 16px;
  color: var(--text-sub);
  text-align: center;
  font-size: 13px;
  line-height: 1.5;
}

.qr-image {
  width: 220px;
  height: 220px;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 8px;
  background: #fff;
  box-shadow: var(--shadow-sm);
}

.qr-meta {
  width: 100%;
  text-align: center;
}

.mode-tag {
  display: inline-block;
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 12px;
  background: #fff3e0;
  color: #e65100;
  margin-bottom: 8px;
}

.mode-tag.ok {
  background: #e8f5e9;
  color: #2e7d32;
}

.qr-url {
  font-size: 12px;
  color: var(--primary);
  word-break: break-all;
  line-height: 1.5;
  margin-bottom: 6px;
}

.qr-hint {
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.5;
}

.qr-steps {
  width: 100%;
  background: #f8fbff;
  border: 1px solid #dce8f7;
  border-radius: 10px;
  padding: 12px 14px;
  text-align: left;
}

.steps-title {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 8px;
  color: var(--text-sub);
}

.qr-steps ol {
  margin-left: 18px;
  font-size: 12px;
  color: var(--text-sub);
  line-height: 1.7;
}

.qr-steps code {
  background: #eef4fb;
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 11px;
}

.qr-actions {
  display: flex;
  gap: 10px;
  width: 100%;
}

.qr-actions .btn {
  flex: 1;
  text-align: center;
  text-decoration: none;
}
</style>
