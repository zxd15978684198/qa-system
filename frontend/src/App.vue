<template>
  <div class="wrap">
    <h1>智能问数 · 最小前端（POC-05）</h1>

    <div class="input-row">
      <input
        v-model="question"
        class="q"
        placeholder="输入问句，例如：2024 年下载量前 10 的文献"
        @keyup.enter="ask"
      />
      <button class="go" :disabled="loading" @click="ask">
        {{ loading ? '提问中…' : '提问' }}
      </button>
    </div>

    <div class="presets">
      <span>预设：</span>
      <button
        v-for="p in presets"
        :key="p"
        class="preset"
        :disabled="loading"
        @click="usePreset(p)"
      >{{ p }}</button>
    </div>

    <p v-if="error" class="err">{{ error }}</p>

    <div v-if="data" class="meta">
      <div><b>brief：</b>{{ data.brief || '（空）' }}</div>
      <div><b>assumed：</b>{{ assumedText }}</div>
      <div>
        <b>elapsed_ms：</b>{{ data.elapsed_ms }}　
        <b>row_count：</b>{{ data.row_count }}　
        <b>truncated：</b>{{ String(data.truncated) }}
      </div>
      <div class="chart-tag">
        <b>chart.type：</b><code>{{ chartType }}</code>
        <span v-if="chartX">　x=<code>{{ chartX }}</code></span>
        <span v-if="chartY">　y=<code>{{ chartY }}</code></span>
      </div>
    </div>

    <!-- metric：大数字 -->
    <div v-if="data && chartType === 'metric'" class="metric">
      <div class="metric-num">{{ metricValue }}</div>
      <div class="metric-label">{{ metricLabel }}</div>
    </div>

    <!-- bar / line：ECharts -->
    <div v-if="data && isChart" class="chart-box">
      <div ref="chartEl" class="chart-canvas"></div>
    </div>

    <!-- 表格：任何类型都渲染 columns/rows；metric / table / 未知类型到此为止 -->
    <table v-if="data && data.columns && data.columns.length" class="tbl">
      <thead>
        <tr>
          <th v-for="c in data.columns" :key="c.name">{{ c.label || c.name }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(r, i) in data.rows" :key="i">
          <td v-for="(v, j) in r" :key="j">{{ v === null || v === undefined ? 'NULL' : v }}</td>
        </tr>
      </tbody>
    </table>

    <div v-if="data" class="debug">
      <div class="debug-h">调试区 · 原始 SQL</div>
      <pre>{{ data.sql }}</pre>
      <div class="debug-h">调试区 · 原始响应 JSON</div>
      <pre>{{ raw }}</pre>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'

const presets = [
  '2024 年下载量前 10 的文献',
  '最近 7 天每天的检索次数',
  '按学科统计文献数量和平均下载量'
]

const question = ref(presets[1])
const loading = ref(false)
const error = ref('')
const data = ref(null)
const raw = ref('')
const chartEl = ref(null)

let chart = null

const chartType = computed(() => (data.value && data.value.chart && data.value.chart.type) || 'table')
const chartX = computed(() => (data.value && data.value.chart && data.value.chart.x) || '')
const chartY = computed(() => (data.value && data.value.chart && data.value.chart.y) || '')
const isChart = computed(() => chartType.value === 'bar' || chartType.value === 'line')

const assumedText = computed(() => {
  const a = data.value && data.value.assumed
  return a && a.length ? a.join('；') : '（无）'
})

function colIndex(name) {
  if (!data.value || !name) return -1
  return data.value.columns.findIndex((c) => c.name === name || c.label === name)
}

const metricValue = computed(() => {
  const d = data.value
  if (!d || !d.rows || !d.rows.length) return '—'
  const yi = colIndex(chartY.value)
  const row = d.rows[0]
  const v = yi >= 0 ? row[yi] : row.find((x) => typeof x === 'number')
  return v === undefined || v === null ? '—' : v
})

const metricLabel = computed(() => {
  if (chartY.value) return chartY.value
  const c = data.value && data.value.columns && data.value.columns[0]
  return c ? c.label || c.name : ''
})

function buildOption(type) {
  const d = data.value
  const xi = colIndex(chartX.value)
  const yi = colIndex(chartY.value)
  const xIndex = xi >= 0 ? xi : 0
  const yIndex = yi >= 0 ? yi : 1
  const xs = d.rows.map((r) => String(r[xIndex]))
  const ys = d.rows.map((r) => Number(r[yIndex]))

  return {
    title: {
      text: d.brief || '查询结果',
      left: 'center',
      textStyle: { fontSize: 14, fontWeight: 'normal' }
    },
    tooltip: { trigger: 'axis' },
    grid: { left: 64, right: 32, top: 52, bottom: 64 },
    xAxis: {
      type: 'category',
      data: xs,
      axisLabel: { rotate: xs.length > 5 ? 30 : 0 }
    },
    yAxis: { type: 'value' },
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

async function renderChart() {
  await nextTick()
  if (chart) {
    chart.dispose()
    chart = null
  }
  if (!isChart.value || !chartEl.value) return
  chart = echarts.init(chartEl.value)
  chart.setOption(buildOption(chartType.value))
}

async function ask() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: question.value })
    })
    const text = await res.text()
    raw.value = text
    if (!res.ok) throw new Error('HTTP ' + res.status)
    const json = JSON.parse(text)
    if (!json.ok) throw new Error(json.error || 'ok=false')
    data.value = json
    await renderChart()
  } catch (e) {
    data.value = null
    if (chart) {
      chart.dispose()
      chart = null
    }
    error.value = '请求失败：' + e.message
  } finally {
    loading.value = false
  }
}

function usePreset(p) {
  question.value = p
  ask()
}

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

<style>
body {
  margin: 0;
  font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
  color: #1f2328;
  background: #f6f7f9;
}
.wrap {
  max-width: 960px;
  margin: 0 auto;
  padding: 24px 16px 64px;
}
h1 {
  font-size: 20px;
  margin: 0 0 16px;
}
.input-row {
  display: flex;
  gap: 8px;
}
.q {
  flex: 1;
  padding: 9px 12px;
  font-size: 14px;
  border: 1px solid #d0d7de;
  border-radius: 6px;
  box-sizing: border-box;
}
.go {
  padding: 9px 20px;
  font-size: 14px;
  border: 1px solid #1f6feb;
  background: #1f6feb;
  color: #fff;
  border-radius: 6px;
  cursor: pointer;
}
.go:disabled {
  opacity: 0.55;
  cursor: default;
}
.presets {
  margin-top: 10px;
  font-size: 12px;
  color: #57606a;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}
.preset {
  font-size: 12px;
  padding: 3px 8px;
  border: 1px solid #d0d7de;
  background: #fff;
  border-radius: 12px;
  cursor: pointer;
  color: #0969da;
}
.err {
  margin-top: 14px;
  padding: 10px 12px;
  background: #fff1f0;
  border: 1px solid #ffccc7;
  color: #b42318;
  border-radius: 6px;
  font-size: 13px;
  white-space: pre-wrap;
}
.meta {
  margin-top: 14px;
  padding: 10px 12px;
  background: #fff;
  border: 1px solid #e1e4e8;
  border-radius: 6px;
  font-size: 13px;
  line-height: 1.9;
}
.chart-tag code {
  background: #eef2f6;
  padding: 1px 5px;
  border-radius: 4px;
}
.chart-box {
  margin-top: 14px;
  background: #fff;
  border: 1px solid #e1e4e8;
  border-radius: 6px;
  padding: 8px;
}
.chart-canvas {
  width: 100%;
  height: 340px;
}
.metric {
  margin-top: 14px;
  padding: 24px;
  background: #fff;
  border: 1px solid #e1e4e8;
  border-radius: 6px;
  text-align: center;
}
.metric-num {
  font-size: 44px;
  font-weight: 600;
  color: #1f6feb;
  line-height: 1.2;
}
.metric-label {
  margin-top: 6px;
  font-size: 13px;
  color: #57606a;
}
.tbl {
  width: 100%;
  margin-top: 14px;
  border-collapse: collapse;
  background: #fff;
  font-size: 13px;
}
.tbl th,
.tbl td {
  border: 1px solid #e1e4e8;
  padding: 7px 10px;
  text-align: left;
}
.tbl th {
  background: #f3f5f7;
  font-weight: 600;
}
.tbl tbody tr:nth-child(even) {
  background: #fafbfc;
}
.debug {
  margin-top: 18px;
  background: #fff;
  border: 1px dashed #d0d7de;
  border-radius: 6px;
  padding: 10px 12px;
}
.debug-h {
  font-size: 12px;
  font-weight: 600;
  color: #57606a;
  margin: 6px 0 4px;
}
.debug pre {
  margin: 0;
  padding: 8px 10px;
  background: #f6f8fa;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-all;
  overflow-x: auto;
}
</style>
