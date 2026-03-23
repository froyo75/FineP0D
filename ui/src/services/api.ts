import axios, { type AxiosInstance } from 'axios'
import type {
  ApiResponse,
  ModelListData,
  DatasetListData,
  TuneListData,
  TuneStatusData,
  ModelAction,
  DatasetAction,
  TuneAction,
} from '@/types'

let client: AxiosInstance = createClient('', '')

// Create new client
function createClient(baseURL: string, sessionKey: string): AxiosInstance {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (baseURL.includes('ngrok')) {
    headers['ngrok-skip-browser-warning'] = '1' // header to bypass the ngrok reminder
  }
  if (sessionKey) {
    headers['X-Session-Key'] = sessionKey
  }
  return axios.create({ baseURL, headers, timeout: 30000 })
}

export function setBaseURL(url: string, sessionKey: string) {
  client = createClient(url, sessionKey)
}

function parseDownloadError(res: { status: number; data: Blob; statusText: string }): Promise<string> {
  return (res.data as Blob).text().then((text) => {
    try {
      const data = JSON.parse(text) as { detail?: string | string[]; message?: string }
      const d = data.detail ?? data.message
      return (Array.isArray(d) ? d[0] : d) || text || res.statusText
    } catch {
      return text || res.statusText
    }
  })
}

function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

// Get health
export async function checkHealth(url: string): Promise<boolean> {
  try {
    const res = await axios.get(`${url}/health`, {
      headers: url.includes('ngrok') ? { 'ngrok-skip-browser-warning': '1' } : undefined, // header to bypass the ngrok reminder
      timeout: 5000,
    })
    return res.status === 200
  } catch {
    return false
  }
}

// Handle models
export async function listModels(): Promise<ApiResponse<ModelListData>> {
  const { data } = await client.get('/model/list')
  return data
}

export async function modelAction(body: ModelAction): Promise<ApiResponse> {
  const { data } = await client.post('/model', body)
  return data
}

export async function downloadModelFile(name: string): Promise<void> {
  const res = await client.get('/model/download', {
    params: { name },
    responseType: 'blob',
    validateStatus: () => true,
    timeout: 300000,
  })
  const contentType = String(res.headers['content-type'] || '').toLowerCase()
  if (res.status !== 200 || contentType.includes('application/json')) {
    throw new Error(await parseDownloadError(res))
  }
  const contentDisposition = String(res.headers['content-disposition'])
  const filename = /filename="?([^"]+)"?/i.exec(contentDisposition)?.[1] || `${name}.tar.gz`
  triggerBlobDownload(res.data as Blob, filename)
}

async function uploadResource(endpoint: '/model/upload' | '/dataset/upload' | '/tune/upload', file: File, onProgress?: (percent: number) => void): Promise<ApiResponse> {
  const form = new FormData()
  form.append('file', file)

  const { data } = await client.post(endpoint, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 0,
    onUploadProgress: (evt) => {
      const total = evt.total ?? file.size
      if (!total) return
      const percent = Math.round((evt.loaded * 100) / total)
      onProgress?.(Math.max(0, Math.min(100, percent)))
    },
  })

  return data
}

export async function uploadModel(file: File, onProgress?: (percent: number) => void): Promise<ApiResponse> {
  return uploadResource('/model/upload', file, onProgress)
}

// Handle datasets
export async function listDatasets(): Promise<ApiResponse<DatasetListData>> {
  const { data } = await client.get('/dataset/list')
  return data
}

export async function datasetAction(body: DatasetAction): Promise<ApiResponse> {
  const { data } = await client.post('/dataset', body)
  return data
}

export async function uploadDataset(file: File, onProgress?: (percent: number) => void): Promise<ApiResponse> {
  return uploadResource('/dataset/upload', file, onProgress)
}

// Handle tunes
export async function listTunes(): Promise<ApiResponse<TuneListData>> {
  const { data } = await client.get('/tune/list')
  return data
}

export async function tuneAction(body: TuneAction): Promise<ApiResponse> {
  const { data } = await client.post('/tune', body)
  return data
}

export async function tuneStatus(): Promise<ApiResponse<TuneStatusData>> {
  const { data } = await client.get('/tune/status')
  return data
}

export async function uploadTune(file: File, onProgress?: (percent: number) => void): Promise<ApiResponse> {
  return uploadResource('/tune/upload', file, onProgress)
}

export async function downloadTuneConfig(name: string): Promise<void> {
  const res = await client.get('/tune/download', {
    params: { name },
    responseType: 'blob',
    validateStatus: () => true,
    timeout: 30000,
  })
  const contentType = String(res.headers['content-type'] || '').toLowerCase()
  if (res.status !== 200 || contentType.includes('application/json')) {
    throw new Error(await parseDownloadError(res))
  }
  const contentDisposition = String(res.headers['content-disposition'] || '')
  const filename = /filename="?([^"]+)"?/i.exec(contentDisposition)?.[1] || name
  triggerBlobDownload(res.data as Blob, filename)
}

export async function fetchTuneConfigContent(name: string): Promise<string> {
  const res = await client.get('/tune/download', {
    params: { name, t: Date.now() },
    responseType: 'text',
    validateStatus: () => true,
    timeout: 30000,
  })
  const contentType = String(res.headers['content-type'] || '').toLowerCase()
  if (res.status !== 200 || contentType.includes('application/json')) {
    const err = typeof res.data === 'string' ? res.data : String(res.data)
    let message = res.statusText
    try {
      const data = JSON.parse(err) as { detail?: string | string[]; message?: string }
      const d = data.detail ?? data.message
      message = (Array.isArray(d) ? d[0] : d) || message
    } catch {
      message = err || message
    }
    throw new Error(message)
  }
  return res.data
}

// Handle logs
export async function fetchLogs(signal?: AbortSignal): Promise<string> {
  const res = await client.get('/logs/download', {
    params: { t: Date.now() },
    responseType: 'text',
    validateStatus: () => true,
    signal,
  })
  if (res.status !== 200) {
    const text = typeof res.data === 'string' ? res.data : String(res.data)
    let message = res.statusText
    try {
      const data = JSON.parse(text) as { detail?: string | string[]; message?: string }
      const d = data.detail ?? data.message
      message = (Array.isArray(d) ? d[0] : d) || message
    } catch {
      message = text || message
    }
    throw new Error(message)
  }
  return res.data
}

export async function downloadLogFile(): Promise<void> {
  const res = await client.get('/logs/download', {
    responseType: 'blob',
    validateStatus: () => true,
    timeout: 60000,
  })
  const contentType = String(res.headers['content-type'] || '').toLowerCase()
  if (res.status !== 200 || contentType.includes('application/json')) {
    throw new Error(await parseDownloadError(res))
  }
  const contentDisposition = String(res.headers['content-disposition'])
  const filename = /filename="?([^"]+)"?/i.exec(contentDisposition)?.[1] || 'axolotl.log'
  triggerBlobDownload(res.data as Blob, filename)
}

export async function resetLogs(): Promise<ApiResponse> {
  const { data } = await client.get('/logs/reset')
  return data
}