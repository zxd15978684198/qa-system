/**
 * 与 C1 对齐的类型说明（JS 无类型系统，这里只做文档 + 运行时校验）。
 *
 * 成功响应 12 键：
 *   ok, sql, columns[{name,label,type}], rows, row_count, truncated,
 *   chart{type,x,y}, brief, assumed[], elapsed_ms, tokens{input,output}, retried
 * 失败响应：ok:false + error{code,reason,message,detail} + elapsed_ms + retried
 */

export const CHART_TYPES = ['table', 'bar', 'line', 'metric']

export const ERROR_CODES = {
  NOT_DATA_QUESTION: '这不是一个可以查询文献数据的问题',
  SQL_REJECTED: '生成的 SQL 未通过只读检查',
  SQL_EXEC_FAILED: 'SQL 执行失败',
  MODEL_OUTPUT_INVALID: '模型没有按要求返回结构',
  TIMEOUT: '查询超时'
}

/** 把后端返回的 chart 对象规整成前端能用的形状（未知类型一律降级 table）。 */
export function normalizeChart(chart) {
  const type = chart && CHART_TYPES.includes(chart.type) ? chart.type : 'table'
  return {
    type,
    x: (chart && chart.x) || '',
    y: (chart && chart.y) || ''
  }
}
