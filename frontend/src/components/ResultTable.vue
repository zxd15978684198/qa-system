<template>
  <table v-if="columns && columns.length" class="tbl">
    <thead>
      <tr>
        <th v-for="c in columns" :key="c.name">{{ c.label || c.name }}</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="(r, i) in rows" :key="i">
        <td v-for="(v, j) in r" :key="j">{{ v === null || v === undefined ? 'NULL' : v }}</td>
      </tr>
    </tbody>
  </table>
</template>

<script setup>
defineProps({
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] }
})
</script>
