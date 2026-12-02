<template>
  <n-collapse class="debug-collapse">
    <n-collapse-item title="调试区" name="debug">
      <n-descriptions label-placement="left" bordered :column="2" size="small" class="debug-fields">
        <n-descriptions-item label="elapsed_ms">{{ elapsedMs ?? '—' }}</n-descriptions-item>
        <n-descriptions-item label="retried">{{ retried === undefined ? '—' : String(retried) }}</n-descriptions-item>
        <n-descriptions-item label="tokens.input">{{ tokens?.input ?? '—' }}</n-descriptions-item>
        <n-descriptions-item label="tokens.output">{{ tokens?.output ?? '—' }}</n-descriptions-item>
      </n-descriptions>

      <div class="debug-section">
        <div class="debug-section-head">
          <n-text strong>原始 SQL</n-text>
          <n-button size="tiny" @click="copySql">复制 SQL</n-button>
        </div>
        <pre class="code-block">{{ sql || '—' }}</pre>
      </div>

      <div class="debug-section">
        <n-text strong>原始响应 JSON</n-text>
        <pre class="code-block">{{ raw || '—' }}</pre>
      </div>
    </n-collapse-item>
  </n-collapse>
</template>

<script setup>
import { useMessage } from 'naive-ui'

const props = defineProps({
  sql: { type: String, default: '' },
  raw: { type: String, default: '' },
  elapsedMs: { type: Number, default: undefined },
  tokens: { type: Object, default: undefined },
  retried: { type: Boolean, default: undefined }
})

const message = useMessage()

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
