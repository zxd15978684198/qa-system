/** fetch 封装与错误映射（技术文档 §4.1 C1）。 */

import { errorMessage } from '../types.js'

/**
 * 调一次 /api/ask。
 * 成功返回响应对象；失败抛 Error，message 是给人看的中文。
 */
export async function ask(question, sessionId, options = {}) {
  const body = { question }
  if (sessionId) body.session_id = sessionId

  let res
  try {
    res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: options.signal
    })
  } catch (e) {
    if (e.name === 'AbortError') throw e
    throw new Error('网络不通：' + e.message)
  }

  const text = await res.text()
  if (!res.ok) {
    // 422 是请求体非法，不属于契约里的 5 个错误码
    throw new Error('HTTP ' + res.status + '：' + text.slice(0, 200))
  }

  let json
  try {
    json = JSON.parse(text)
  } catch (e) {
    throw new Error('响应不是合法 JSON：' + text.slice(0, 200))
  }

  if (!json.ok) {
    throw new Error(errorMessage(json.error))
  }
  return { data: json, raw: text }
}

/** GET /api/health，返回 {db, model, demo_data}。 */
export async function health() {
  const res = await fetch('/api/health')
  if (!res.ok) throw new Error('HTTP ' + res.status)
  return res.json()
}
