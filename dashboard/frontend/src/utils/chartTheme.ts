export const palette = [
  '#1976D2', '#00ACC1', '#43A047', '#FB8C00', '#8E24AA', '#E53935',
  '#5C6BC0', '#26A69A', '#7CB342', '#FFA726',
]

export const FONT = {
  sm: 13,
  md: 15,
  lg: 17,
  axis: 14,
  legend: 15,
  tooltip: 15,
}

export const axisCommon = {
  axisLine: { lineStyle: { color: '#d0d7de' } },
  axisLabel: { color: '#555', fontSize: FONT.axis },
  nameTextStyle: { fontSize: FONT.md, color: '#666' },
  splitLine: { lineStyle: { color: '#eef1f5', type: 'dashed' as const } },
}

export const gridCommon = { left: 64, right: 24, top: 32, bottom: 40, containLabel: true }

/** 折线图图例放底部，避免与标题/绘图区挤在一起 */
export const gridWithLegend = { left: 64, right: 24, top: 24, bottom: 72, containLabel: true }

export function legendBottom() {
  return {
    type: 'scroll' as const,
    orient: 'horizontal' as const,
    bottom: 6,
    left: 'center',
    width: '94%',
    itemGap: 32,
    itemWidth: 24,
    itemHeight: 14,
    padding: [4, 8, 4, 8],
    textStyle: { fontSize: FONT.legend, color: '#444', lineHeight: 20 },
    pageIconSize: 14,
    pageTextStyle: { fontSize: FONT.sm },
  }
}

export function lineSeries(name: string, data: (number | null)[], idx: number) {
  return {
    name,
    type: 'line' as const,
    smooth: true,
    showSymbol: false,
    symbolSize: 6,
    lineStyle: { width: 2.5 },
    itemStyle: { color: palette[idx % palette.length] },
    areaStyle: {
      color: {
        type: 'linear' as const,
        x: 0, y: 0, x2: 0, y2: 1,
        colorStops: [
          { offset: 0, color: palette[idx % palette.length] + '33' },
          { offset: 1, color: palette[idx % palette.length] + '05' },
        ],
      },
    },
    data,
  }
}

export function tooltipAxis() {
  return {
    trigger: 'axis' as const,
    backgroundColor: 'rgba(255,255,255,0.96)',
    borderColor: '#e0e0e0',
    textStyle: { color: '#333', fontSize: FONT.tooltip },
    extraCssText: 'box-shadow:0 4px 12px rgba(0,0,0,.08);border-radius:8px;',
  }
}
