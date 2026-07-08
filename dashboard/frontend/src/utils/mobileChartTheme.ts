import { axisCommon, lineSeries, palette, tooltipAxis } from './chartTheme'

export const M_FONT = {
  sm: 11,
  md: 12,
  lg: 13,
  axis: 11,
  legend: 11,
}

export const mobileAxis = {
  axisLine: axisCommon.axisLine,
  axisLabel: { color: '#555', fontSize: M_FONT.axis },
  nameTextStyle: { fontSize: M_FONT.md, color: '#666' },
  splitLine: axisCommon.splitLine,
}

export function mobileLegend() {
  return {
    type: 'scroll' as const,
    orient: 'horizontal' as const,
    bottom: 0,
    left: 'center',
    width: '92%',
    itemGap: 12,
    itemWidth: 16,
    itemHeight: 10,
    textStyle: { fontSize: M_FONT.legend, color: '#444' },
    pageIconSize: 10,
  }
}

export function mobileGrid(bottom = 56) {
  return { left: 8, right: 12, top: 28, bottom, containLabel: true }
}

export function mobileLineSeries(name: string, data: (number | null)[], idx: number) {
  const s = lineSeries(name, data, idx)
  return { ...s, lineStyle: { width: 2 }, areaStyle: undefined }
}

export { palette, tooltipAxis }
