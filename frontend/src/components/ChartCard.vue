<template>
  <n-card v-if="type === 'metric'" class="metric-card" :bordered="false">
    <n-statistic :label="metricLabel" :value="metricValue" />
  </n-card>
  <n-card v-else-if="isChart" class="chart-card" :bordered="false">
    <div ref="el" class="chart-canvas"></div>
  </n-card>
</template>

<script setup>
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue'
// 按需引入：只注册实际用到的图表与组件，避免把整个 echarts 打进产物
import * as echarts from 'echarts/core'
import { BarChart, LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, TitleComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([BarChart, LineChart, GridComponent, TooltipComponent, TitleComponent, CanvasRenderer])

const props = defineProps({
  type: { type: String, default: 'table' },
  x: { type: String, default: '' },
  y: { type: String, default: '' },
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
  brief: { type: String, default: '' }
})

const el = ref(null)
let chart = null

const isChart = computed(() => props.type === 'bar' || props.type === 'line')

function colIndex(name) {
  return props.columns.findIndex((c) => c.name === name)
}

const metricValue = computed(() => {
  if (!props.rows.length) return ''
  const yi = colIndex(props.y)
  const row = props.rows[0]
  const v = yi >= 0 ? row[yi] : row.find((x) => typeof x === 'number')
  return v === undefined || v === null ? '' : v
})

const metricLabel = computed(() => {
  const yi = colIndex(props.y)
  const c = yi >= 0 ? props.columns[yi] : props.columns[0]
  return (c && (c.label || c.name)) || ''
})

function buildOption(type) {
  const xi = colIndex(props.x)
  const yi = colIndex(props.y)
  const xIndex = xi >= 0 ? xi : 0
  const yIndex = yi >= 0 ? yi : 1
  const xs = props.rows.map((r) => String(r[xIndex]))
  const ys = props.rows.map((r) => Number(r[yIndex]))
  // 轴名取列的中文标签（后端已推导），没标签时退回原名；两者都没有就留空
  const xCol = props.columns[xIndex]
  const yCol = props.columns[yIndex]
  const xName = (xCol && (xCol.label || xCol.name)) || ''
  const yName = (yCol && (yCol.label || yCol.name)) || ''

  return {
    title: {
      text: props.brief || '查询结果',
      left: 'center',
      textStyle: { fontSize: 14, fontWeight: 'normal' }
    },
    tooltip: { trigger: 'axis' },
    grid: { left: 72, right: 32, top: 52, bottom: 84 },
    xAxis: {
      type: 'category',
      data: xs,
      name: xName,
      nameLocation: 'middle',
      nameGap: 64,
      nameTextStyle: { color: '#888', fontSize: 12 },
      axisLabel: { rotate: xs.length > 5 ? 30 : 0 }
    },
    yAxis: {
      type: 'value',
      name: yName,
      nameLocation: 'middle',
      nameGap: 52,
      nameTextStyle: { color: '#888', fontSize: 12 }
    },
    series: [
      {
        type,
        data: ys,
        smooth: type === 'line',
        barMaxWidth: 48,
        symbolSize: 6
      }
    ]
  }
}

async function render() {
  await nextTick()
  if (chart) {
    chart.dispose()
    chart = null
  }
  if (!isChart.value || !el.value) return
  chart = echarts.init(el.value)
  chart.setOption(buildOption(props.type))
}

watch(() => [props.type, props.rows, props.x, props.y], render, { immediate: true })

function onResize() {
  if (chart) chart.resize()
}
window.addEventListener('resize', onResize)

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  if (chart) {
    chart.dispose()
    chart = null
  }
})
</script>

<style scoped>
.chart-canvas {
  width: 100%;
  height: 340px;
}
.metric-card {
  text-align: center;
  padding: 24px 0;
}
</style>
