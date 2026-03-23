export type NotifyType = 'success' | 'error' | 'warning' | 'info'

export type NotifyPayload = { mode: string; message: string; type: NotifyType }

export type NotifyCallback = (payload: NotifyPayload) => void

export function connectNotifyWebSocket(baseUrl: string, sessionKey: string, onNotify: NotifyCallback): () => void {
  const wsUrl = baseUrl.replace(/^https/, 'wss').replace(/^http/, 'ws') + '/ws'
  const ws = new WebSocket(wsUrl)

  ws.onopen = () => {
    ws.send(JSON.stringify({ 'X-Session-Key': sessionKey }))
  }

  ws.onmessage = (e) => {
    try {
      const payload = JSON.parse(e.data) as NotifyPayload
      if (payload.message != null && payload.type != null) {
        onNotify(payload)
      }
    } catch {
      console.error('[WS] Invalid message:', e.data)
    }
  }

  ws.onerror = () => console.error('[WS] Error')
  ws.onclose = (e) => {
    if (e.code === 4001) console.error('[WS] Auth rejected - check session key')
  }

  return () => ws.close()
}
