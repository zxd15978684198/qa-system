<template>
  <n-collapse class="debug-collapse">
    <n-collapse-item title="调试区" name="debug">
      <!-- 字段区：左列是给人看的中文说明，右列小字保留原始字段名，便于和接口 JSON 对上 -->
      <n-descriptions label-placement="left" bordered :column="2" size="small" class="debug-fields">
        <n-descriptions-item>
          <template #label>耗时 <span class="raw-key">elapsed_ms</span></template>
          {{ elapsedMs == null ? '—' : `${elapsedMs} ms` }}
        </n-descriptions-item>
        <n-descriptions-item>
          <template #label>是否重试 <span class="raw-key">retried</span></template>
          {{ retried === undefined ? '—' : (retried ? '是（自修复一次）' : '否') }}
        </n-descriptions-item>
        <n-descriptions-item>
          <template #label>输入 token <span class="raw-key">tokens.input</span></template>
          {{ tokens?.input ?? '—' }}
        </n-descriptions-item>
        <n-descriptions-item>
          <template #label>输出 token <span class="raw-key">tokens.output</span></template>
          {{ tokens?.output ?? '—' }}
        </n-descriptions-item>
      </n-descriptions>

      <div class="debug-section">
        <div class="debug-section-head">
          <n-text strong>原始 SQL</n-text>
          <n-button size="tiny" @click="copySql">复制 SQL</n-button>
        </div>
        <pre class="code-block">{{ sql || '—' }}</pre>
      </div>

      <div class="debug-section">
        <div class="debug-section-head">
          <n-text strong>原始响应 JSON</n-text>
          <n-button size="tiny" @click="toggleRaw">{{ showRaw ? '收起' : '展开' }}</n-button>
        </div>
        <pre v-if="showRaw" class="code-block">{{ prettyRaw }}</pre>
        <n-text v-else depth="3" class="raw-hint">已折叠（约 {{ rawBytes }} 字节）。展开可看到完整响应，含 rows 与 columns。</n-text>
      </div>
    </n-collapse-item>
  </n-collapse>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useMessage } from 'naive-ui'

const props = defineProps({
  sql: { type: String, default: '' },
  raw: { type: String, default: '' },
  elapsedMs: { type: Number, default: undefined },
  tokens: { type: Object, default: undefined },
  retried: { type: Boolean, default: undefined }
})

const message = useMessage()

// 原始 JSON 默认折叠：演示时展开它只是为了证明「数据真来自后端」，
// 不需要一眼看到全部内容；但 JSON 本体要缩进，不能挤成一行。
const showRaw = ref(false)

const rawBytes = computed(() => (props.raw ? new TextEncoder().encode(props.raw).length : 0))

const prettyRaw = computed(() => {
  if (!props.raw) return '—'
  try {
    return JSON.stringify(JSON.parse(props.raw), null, 2)
  } catch {
    return props.raw
  }
})

function toggleRaw() {
  showRaw.value = !showRaw.value
}

async function copySql() {
  if (!props.sql) return
  try {
    await navigator.clipboard.writeText(props.sql)
    message.success('SQL 已复制')
  } catch {
    message.error('复制失败，请手动选择')
  }
}
</script>

<style scoped>
.debug-fields {
  margin-bottom: 16px;
}
/* 原始字段名：小一号、灰一点，不与中文标签抢注意力，但仍可对照接口 */
.raw-key {
  margin-left: 4px;
  font-family: "SFMono-Regular", Consolas, "Liberation Mono", monospace;
  font-size: 11px;
  color: #9ca3af;
}
.raw-hint {
  display: block;
  padding: 8px 12px;
  font-size: 12px;
}
.debug-section {
  margin-top: 12px;
  margin-bottom: 12px;
}
.debug-section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}
.code-block {
  margin: 0;
  padding: 12px;
  background: #f6f8fa;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  font-family: "SFMono-Regular", Consolas, "Liberation Mono", monospace;
  font-size: 13px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 300px;
  overflow: auto;
}
</style>
