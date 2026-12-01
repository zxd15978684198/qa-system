<template>
  <div class="debug">
    <div class="debug-h">调试区 · 原始 SQL</div>
    <pre>{{ sql }}</pre>
    <div class="debug-h">调试区 · 原始响应 JSON</div>
    <pre>{{ raw }}</pre>
  </div>
</template>

<script setup>
defineProps({
  sql: { type: String, default: '' },
  raw: { type: String, default: '' }
})
</script>
