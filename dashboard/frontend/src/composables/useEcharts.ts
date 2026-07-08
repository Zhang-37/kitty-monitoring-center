import * as echarts from 'echarts'
import { onUnmounted } from 'vue'
export function useEcharts() {
  const instances = new Map<string, echarts.ECharts>()

  function init(key: string, el: HTMLElement | undefined) {
    if (!el) return null
    const existing = instances.get(key)
    if (existing) {
      existing.dispose()
      instances.delete(key)
    }
    const chart = echarts.init(el)
    instances.set(key, chart)
    return chart
  }

  function get(key: string) {
    return instances.get(key) ?? null
  }

  function dispose(key: string) {
    instances.get(key)?.dispose()
    instances.delete(key)
  }

  function disposeAll() {
    instances.forEach((c) => c.dispose())
    instances.clear()
  }

  function resizeAll() {
    requestAnimationFrame(() => {
      instances.forEach((c) => c.resize())
    })
  }

  function bindResize() {
    const handler = () => resizeAll()
    window.addEventListener('resize', handler)
    onUnmounted(() => window.removeEventListener('resize', handler))
    return handler
  }

  return { init, get, dispose, disposeAll, resizeAll, bindResize }
}
