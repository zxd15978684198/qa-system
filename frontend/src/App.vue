<template>
  <n-config-provider :locale="zhCN" :date-locale="dateZhCN">
    <n-message-provider>
      <div class="wrap">
        <n-space vertical :size="16">
          <n-page-header>
            <template #title>
              <n-h1 class="page-title">智能问数系统</n-h1>
            </template>
            <template #subtitle>
              <n-text depth="3">用中文提问，自动生成只读 SQL 并展示图表</n-text>
            </template>
          </n-page-header>

          <n-alert v-if="dbError" type="error" title="数据库未就绪" :show-icon="false">
            无法连接数据库，请检查 MySQL 容器是否启动，或稍后刷新页面重试。
          </n-alert>

          <AskForm
            v-model="question"
            :loading="loading"
            :slow-hint="slowHint"
            :presets="presets"
            @submit="ask"
            @pick="usePreset"
            @cancel="cancelAsk"
          />

          <n-spin :show="loading">
            <template #description>正在生成 SQL 并查询数据…</template>

            <n-alert v-if="error" type="error" :show-icon="false" class="error-alert">
              {{ error }}
            </n-alert>

            <template v-if="data">
              <n-card class="meta-card" :bordered="false" size="small">
                <n-space vertical :size="4">
                  <n-text><b>brief：</b>{{ data.brief || '（空）' }}</n-text>
                  <n-text depth="2"><b>assumed：</b>{{ assumedText }}</n-text>
                  <n-space :size="16" wrap>
                    <n-text depth="2"><b>elapsed_ms：</b>{{ data.elapsed_ms }}</n-text>
                    <n-text depth="2"><b>row_count：</b>{{ data.row_count }}</n-text>
                    <n-text depth="2"><b>truncated：</b>{{ String(data.truncated) }}</n-text>
                    <n-tag size="small" :bordered="false" type="info">chart: {{ chart.type }}</n-tag>
                  </n-space>
                </n-space>
              </n-card>

              <ChartCard
                v-if="data.row_count > 0"
                :type="chart.type"
                :x="chart.x"
                :y="chart.y"
                :columns="data.columns"
                :rows="data.rows"
                :brief="data.brief"
              />

              <ResultTable
                :columns="data.columns"
                :rows="data.rows"
                :truncated="data.truncated"
              />

              <DebugBar
                :sql="data.sql"
                :raw="raw"
                :elapsed-ms="data.elapsed_ms"
                :tokens="data.tokens"
                :retried="data.retried"
              />
            </template>
          </n-spin>
        </n-space>
      </div>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { zhCN, dateZhCN } from 'naive-ui'
import AskForm from './components/AskForm.vue'
import ResultTable from './components/ResultTable.vue'
import ChartCard from './components/ChartCard.vue'
import DebugBar from './components/DebugBar.vue'
import { ask as askApi, health as healthApi } from './api/client.js'
import { normalizeChart } from './types.js'

const presets = [
  '2024 年下载量前 10 的文献',
  '最近 7 天每天的检索次数',
  '按学科统计文献数量和平均下载量'
]

const question = ref(presets[1])
const loading = ref(false)
const slowHint = ref(false)
const error = ref('')
const data = ref(null)
const raw = ref('')
const dbError = ref(false)

let abortController = null
let slowTimer = null

const chart = computed(() => normalizeChart(data.value && data.value.chart))

const assumedText = computed(() => {
  const a = data.value && data.value.assumed
  return a && a.length ? a.join('；') : '（无）'
})

onMounted(async () => {
  try {
    const h = await healthApi()
    dbError.value = !h.db
  } catch {
    dbError.value = true
  }
})

async function ask() {
  if (loading.value || !question.value.trim()) return
  loading.value = true
  slowHint.value = false
  error.value = ''
  abortController = new AbortController()
  slowTimer = setTimeout(() => { slowHint.value = true }, 15000)
  try {
    const res = await askApi(question.value, undefined, { signal: abortController.signal })
    data.value = res.data
    raw.value = res.raw
  } catch (e) {
    if (e.name === 'AbortError') {
      error.value = '已取消本次提问'
    } else {
      error.value = e.message
    }
    data.value = null
    raw.value = ''
  } finally {
    loading.value = false
    slowHint.value = false
    clearTimeout(slowTimer)
    slowTimer = null
    abortController = null
  }
}

function cancelAsk() {
  if (abortController) abortController.abort()
}

function usePreset(p) {
  question.value = p
  ask()
}

onBeforeUnmount(() => {
  if (abortController) abortController.abort()
  if (slowTimer) clearTimeout(slowTimer)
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
.page-title {
  margin: 0;
  font-size: 24px;
}
.error-alert {
  margin-top: 8px;
}
.ask-card,
.meta-card,
.result-card,
.chart-card,
.metric-card,
.debug-collapse {
  margin-top: 8px;
}
</style>
