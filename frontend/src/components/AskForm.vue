<template>
  <div class="ask-form">
    <div class="input-row">
      <input
        :value="modelValue"
        class="q"
        placeholder="输入问句，例如：2024 年下载量前 10 的文献"
        @input="$emit('update:modelValue', $event.target.value)"
        @keyup.enter="$emit('submit')"
      />
      <button class="go" :disabled="loading" @click="$emit('submit')">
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
        @click="$emit('pick', p)"
      >{{ p }}</button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  presets: { type: Array, default: () => [] }
})
defineEmits(['update:modelValue', 'submit', 'pick'])
</script>
