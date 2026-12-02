<template>
  <n-card v-if="columns && columns.length" class="result-card" :bordered="false">
    <n-alert v-if="truncated" type="warning" :show-icon="false" class="truncate-alert">
      仅显示前 1000 行，结果已截断
    </n-alert>
    <n-data-table
      :columns="tableColumns"
      :data="tableData"
      :bordered="false"
      :single-line="false"
      size="small"
      :scroll-x="scrollX"
      :pagination="pagination"
      :row-key="rowKey"
    >
      <template #empty>
        <n-empty description="该条件下没有数据" />
      </template>
    </n-data-table>
  </n-card>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
  truncated: { type: Boolean, default: false }
})

const tableColumns = computed(() =>
  props.columns.map((c) => ({
    title: c.label || c.name,
    key: c.name,
    ellipsis: { tooltip: true }
  }))
)

const tableData = computed(() =>
  props.rows.map((r, i) => {
    const obj = { __index: i }
    props.columns.forEach((c, j) => {
      obj[c.name] = r[j] === null || r[j] === undefined ? 'NULL' : r[j]
    })
    return obj
  })
)

const scrollX = computed(() => props.columns.length * 180)

function rowKey(row) {
  return row.__index
}

const pagination = computed(() =>
  props.rows.length > 20 ? { pageSize: 20 } : false
)
</script>

<style scoped>
.truncate-alert {
  margin-bottom: 12px;
}
</style>
