<template>
  <n-card class="ask-card" :bordered="false">
    <n-space vertical :size="12">
      <n-input
        :value="modelValue"
        type="textarea"
        :autosize="{ minRows: 2, maxRows: 4 }"
        placeholder="输入问句，例如：2024 年下载量前 10 的文献"
        :disabled="loading"
        @update:value="$emit('update:modelValue', $event)"
        @keyup.enter.exact="submit"
      />
      <n-space justify="space-between" align="center">
        <n-space :size="8" wrap>
          <n-tag
            v-for="p in presets"
            :key="p"
            size="small"
            round
            :disabled="loading"
            class="preset-tag"
            @click="$emit('pick', p)"
          >{{ p }}</n-tag>
        </n-space>
        <n-space :size="8">
          <n-button
            type="primary"
            :loading="loading"
            :disabled="!modelValue.trim()"
            @click="submit"
          >{{ loading ? '提问中…' : '提问' }}</n-button>
          <n-button v-if="loading" quaternary type="error" @click="$emit('cancel')">取消</n-button>
        </n-space>
      </n-space>
      <n-text v-if="loading && slowHint" depth="3" class="slow-hint">
        仍在处理，模型响应较慢时可能需要 30 秒以上
      </n-text>
    </n-space>
  </n-card>
</template>

<script setup>
defineProps({
  modelValue: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  slowHint: { type: Boolean, default: false },
  presets: { type: Array, default: () => [] }
})
const emit = defineEmits(['update:modelValue', 'submit', 'pick', 'cancel'])

function submit() {
  emit('submit')
}
</script>

<style scoped>
.preset-tag {
  cursor: pointer;
}
.preset-tag:hover {
  opacity: 0.8;
}
.slow-hint {
  font-size: 12px;
}
</style>
