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
  MODEL_OUTPUT_INVALID: '模型这次没答好，换个问法试试',
  TIMEOUT: '查询超时，请缩小范围或换个问法'
}

export const SQL_REJECTED_REASONS = {
  NOT_READ: '只允许查询，不能修改数据',
  MULTI: '一次只能执行一条查询',
  UNKNOWN_TABLE: '查询了不在数据范围内的表',
  UNKNOWN_COLUMN: '查询了不在数据范围内的字段',
  DANGEROUS_FUNC: '查询包含危险函数或写文件操作',
  PARSE: '生成的 SQL 无法解析'
}

export function errorMessage(err) {
  if (!err) return '未知错误'
  let msg = err.message || ERROR_CODES[err.code] || '未知错误'
  if (err.code === 'SQL_REJECTED' && err.reason) {
    const reason = SQL_REJECTED_REASONS[err.reason]
    if (reason) msg += `：${reason}`
  }
  if (err.detail) msg += `（${err.detail}）`
  return msg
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
