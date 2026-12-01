<template>
  <div class="wrap">
    <h1>智能问数 · 最小前端</h1>

    <AskForm
      v-model="question"
      :loading="loading"
      :presets="presets"
      @submit="ask"
      @pick="usePreset"
    />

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
        <b>chart.type：</b><code>{{ chart.type }}</code>
        <span v-if="chart.x">　x=<code>{{ chart.x }}</code></span>
        <span v-if="chart.y">　y=<code>{{ chart.y }}</code></span>
      </div>
    </div>

    <ChartCard
      v-if="data"
      :type="chart.type"
      :x="chart.x"
      :y="chart.y"
      :columns="data.columns"
      :rows="data.rows"
      :brief="data.brief"
    />

    <ResultTable v-if="data" :columns="data.columns" :rows="data.rows" />

    <DebugBar v-if="data" :sql="data.sql" :raw="raw" />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import AskForm from './components/AskForm.vue'
import ResultTable from './components/ResultTable.vue'
import ChartCard from './components/ChartCard.vue'
import DebugBar from './components/DebugBar.vue'
import { ask as askApi } from './api/client.js'
import { normalizeChart } from './types.js'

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

const chart = computed(() => normalizeChart(data.value && data.value.chart))

const assumedText = computed(() => {
  const a = data.value && data.value.assumed
  return a && a.length ? a.join('；') : '（无）'
})

async function ask() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    const res = await askApi(question.value)
    data.value = res.data
    raw.value = res.raw
  } catch (e) {
    data.value = null
    raw.value = ''
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function usePreset(p) {
  question.value = p
  ask()
}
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
