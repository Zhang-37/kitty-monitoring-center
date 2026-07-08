import { onMounted, onUnmounted, ref } from 'vue'

const DESIGN_WIDTH = 2560
const DESIGN_HEIGHT = 1440

export function useScale() {
  const scale = ref(1)
  const offsetX = ref(0)
  const offsetY = ref(0)

  const update = () => {
    const sw = window.innerWidth / DESIGN_WIDTH
    const sh = window.innerHeight / DESIGN_HEIGHT
    scale.value = Math.min(sw, sh)
    offsetX.value = (window.innerWidth - DESIGN_WIDTH * scale.value) / 2
    offsetY.value = (window.innerHeight - DESIGN_HEIGHT * scale.value) / 2
  }

  onMounted(() => {
    update()
    window.addEventListener('resize', update)
  })

  onUnmounted(() => {
    window.removeEventListener('resize', update)
  })

  return { scale, offsetX, offsetY, designWidth: DESIGN_WIDTH, designHeight: DESIGN_HEIGHT }
}

export function useCarousel<T>(items: () => T[], intervalMs = 8000) {
  const index = ref(0)
  const playing = ref(true)
  let timer: ReturnType<typeof setInterval> | null = null

  const current = () => {
    const list = items()
    return list.length ? list[index.value % list.length] : null
  }

  const next = () => {
    const list = items()
    if (list.length) index.value = (index.value + 1) % list.length
  }

  const start = () => {
    stop()
    if (playing.value) timer = setInterval(next, intervalMs)
  }

  const stop = () => {
    if (timer) clearInterval(timer)
    timer = null
  }

  const toggle = () => {
    playing.value = !playing.value
    playing.value ? start() : stop()
  }

  onMounted(start)
  onUnmounted(stop)

  return { index, playing, current, next, toggle, start, stop }
}
