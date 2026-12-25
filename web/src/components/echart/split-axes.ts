import type { EChartsOption } from 'echarts'

const LEFT = 76

/**
 * 两条数值轴的图拆成上下两格，共用同一条类目轴。
 * 两个单位放在一张图里，交叉点和高低关系没有意义，容易读错
 */
export function splitAxes(option: EChartsOption): EChartsOption {
  const { yAxis, xAxis, grid, series, dataZoom } = option as Recordable
  const x = Array.isArray(xAxis) ? xAxis[0] : xAxis
  if (
    !Array.isArray(yAxis) ||
    yAxis.length !== 2 ||
    yAxis.some((axis) => axis?.type === 'category') ||
    (Array.isArray(xAxis) && xAxis.length > 1) ||
    Array.isArray(grid) ||
    !x ||
    !Array.isArray(series)
  ) {
    return option
  }
  const second = series.filter((item) => item?.yAxisIndex === 1).length
  if (!second || second === series.length) {
    return option
  }

  const side = { left: LEFT, right: 24, containLabel: false }
  const bottom = grid?.bottom ?? (dataZoom ? 56 : 32)
  return {
    ...option,
    grid: [
      { ...side, top: 60, bottom: '48%' },
      { ...side, top: '62%', bottom }
    ],
    axisPointer: { link: [{ xAxisIndex: 'all' }] },
    xAxis: [
      // 上格只留轴线，日期或类目写在下格
      { ...x, name: '', gridIndex: 0, axisLabel: { ...x.axisLabel, show: false } },
      { ...x, gridIndex: 1, axisLine: { ...x.axisLine, onZero: false } }
    ],
    yAxis: yAxis.map((axis, index) => ({
      splitNumber: 3,
      ...axis,
      gridIndex: index,
      position: 'left',
      offset: 0,
      alignTicks: false
    })),
    series: series.map((item) => ({ ...item, xAxisIndex: item.yAxisIndex === 1 ? 1 : 0 })),
    ...(dataZoom && {
      dataZoom: (Array.isArray(dataZoom) ? dataZoom : [dataZoom]).map((item) => ({
        ...item,
        xAxisIndex: [0, 1]
      }))
    })
  } as EChartsOption
}
