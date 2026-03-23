export interface Server {
  id: string
  name: string
  url: string
  status: 'online' | 'offline' | 'checking'
}

export interface ApiResponse<T = undefined> {
  success: boolean
  message: string
  data?: T
}

export interface ModelListData {
  models: ModelFile[]
}

export interface ModelFile {
  name: string
  size: number
}

export interface DatasetFile {
  path: string
  from_hf: boolean
  size: number
}

export interface DatasetListData {
  datasets: DatasetFile[]
}

export interface TuneListData {
  configs: string[]
}

export interface TuneStatusData {
  config_name?: string
}

export interface ModelAction {
  name: string
  action: 'start' | 'stop' | 'status' | 'delete'
  mode?: 'inference' | 'evaluate'
  lora?: boolean
  options?: string
}

export interface DatasetAction {
  name: string
  action: 'download' | 'delete'
  from_hf: boolean
}

export interface TuneAction {
  name?: string
  action: 'start' | 'resume' | 'stop' | 'status' | 'delete'
  dataset?: string
  options?: string
}
