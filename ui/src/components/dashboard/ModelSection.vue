<script setup lang="ts">
import {
  NButton,
  NSpace,
  NSpin,
  NTag,
  NUpload,
  NSelect,
  NProgress,
  NSwitch,
  NCard,
  NForm,
  NFormItem,
  NInput,
  NPopconfirm,
  useMessage,
  type UploadFileInfo,
} from 'naive-ui'
import { computed, ref, watch } from 'vue'
import type { ModelFile } from '@/types'
import { listModels, modelAction, downloadModelFile, uploadModel } from '@/services/api'
import { useServerStore } from '@/stores/server'

const props = defineProps<{ refreshKey: number }>()

const serverStore = useServerStore()
const message = useMessage()
const loading = ref(false)
const models = ref<ModelFile[]>([])
const modelStatuses = ref<Record<string, { status: string; configName?: string }>>({})
const deletingAll = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)

const actionName = ref('')
const actionMode = ref<'inference' | 'evaluate'>('inference')
const actionLora = ref(false)
const actionOptions = ref('')
const actionLoading = ref(false)
const downloadingModel = ref<string | null>(null)

const modeOptions = [
  { label: 'Inference', value: 'inference' },
  { label: 'Evaluate', value: 'evaluate' },
]

type StatusCategory = 'not ready' | 'running' | 'error' | 'finished' | 'stopped' | 'unknown'

function getModelStatusCategory(status: string | undefined, configName: string | undefined): StatusCategory {
  if (!configName || status === 'killed') return 'not ready'
  if (status === 'error') return 'error'
  if (status === 'running') return 'running'
  if (status === 'stopped') return 'stopped'
  if (status === 'finished') return 'finished'
  return 'unknown'
}

function getModelStatusTagType(category: StatusCategory): 'success' | 'error' | 'warning' | 'default' | 'primary' | 'info' {
  switch (category) {
    case 'not ready': return 'warning'
    case 'finished': return 'success'
    case 'running': return 'success'
    case 'stopped': return 'success'
    case 'error': return 'error'
    default: return 'default'
  }
}

function getModelStatusBadgeText(category: StatusCategory): string {
  switch (category) {
    case 'not ready': return 'not ready'
    case 'running': return 'running'
    case 'stopped': return 'stopped'
    case 'finished': return 'finished'
    case 'error': return 'error'
    default: return 'unknown'
  }
}

const statusCategory = computed(() => (model: string) =>
  getModelStatusCategory(modelStatuses.value[model]?.status, modelStatuses.value[model]?.configName))

const currentRunningModel = computed(() =>
  models.value.find((m) => statusCategory.value(m.name) === 'running')?.name ?? null)

const isModelRunning = computed(() => currentRunningModel.value !== null)

function configDisplayName(configName: string | undefined): string {
  if (!configName) return ''
  return configName.split('/').pop() || configName
}

async function fetchModelStatuses(names: string[]) {
  const statusEntries = await Promise.all(
    names.map(async (name) => {
      try {
        const res = await modelAction({ name, action: 'status' })
        const configName = (res as { data?: { config_name?: string } }).data?.config_name
        return [name, { status: res.message, configName }] as const
      } catch {
        return [name, { status: 'unknown' }] as const
      }
    }),
  )
  modelStatuses.value = Object.fromEntries(statusEntries)
}

async function fetchModels() {
  loading.value = true
  try {
    const res = await listModels()
    models.value = res.success && res.data ? res.data.models : []
    await fetchModelStatuses(models.value.map((m) => m.name))
  } catch {
    message.error('Failed to load models')
  } finally {
    loading.value = false
  }
}

async function doAction(action: 'start' | 'stop') {
  const name = action === 'stop' ? currentRunningModel.value : actionName.value.trim()
  if (!name) {
    message.warning(action === 'stop' ? 'No model running' : 'Select a model')
    return
  }
  actionLoading.value = true
  try {
    const res = await modelAction({
      name,
      action,
      mode: actionMode.value,
      lora: action === 'start' ? actionLora.value : undefined,
      options: action === 'start' && actionOptions.value ? actionOptions.value : undefined,
    })
    res.success ? message.success(res.message) : message.error(res.message)
    await fetchModels()
  } catch {
    message.error(`Failed to ${action} model`)
  } finally {
    actionLoading.value = false
  }
}

async function deleteModel(name: string) {
  try {
    const res = await modelAction({ name, action: 'delete' })
    res.success ? message.success(res.message) : message.error(res.message)
    await fetchModels()
  } catch {
    message.error('Failed to delete model')
  }
}

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B'
  if (bytes === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  const exp = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
  const value = bytes / (1024 ** exp)
  return `${value >= 100 || exp === 0 ? value.toFixed(0) : value.toFixed(1)} ${units[exp]}`
}

async function deleteAllModels() {
  if (!models.value.length) return
  deletingAll.value = true
  const entries = [...models.value]
  let failed = 0
  for (const model of entries) {
    try {
      const res = await modelAction({ name: model.name, action: 'delete' })
      if (!res.success) failed += 1
    } catch {
      failed += 1
    }
  }
  deletingAll.value = false
  if (failed === 0) message.success(`Deleted ${entries.length} model(s)`)
  else message.warning(`Deleted ${entries.length - failed}/${entries.length} model(s)`)
  await fetchModels()
}

async function handleUpload({ file }: { file: UploadFileInfo }) {
  if (!file.file) return
  try {
    uploading.value = true
    uploadProgress.value = 0
    const res = await uploadModel(file.file, (p) => {
      uploadProgress.value = p
    })
    if (res.success) message.success(res.message)
    else message.error(res.message)
    await fetchModels()
  } catch {
    message.error('Upload failed')
  } finally {
    uploading.value = false
    uploadProgress.value = 0
  }
}

async function downloadModelByName(name: string) {
  downloadingModel.value = name
  try {
    await downloadModelFile(name)
    message.success('Download started')
  } catch (e) {
    message.error(e instanceof Error ? e.message : 'Failed to download model')
  } finally {
    downloadingModel.value = null
  }
}

watch(() => serverStore.selectedId, (id) => { if (id) fetchModels() }, { immediate: true })
watch(() => props.refreshKey, fetchModels)
</script>

<template>
  <div>
    <NSpace align="center" :size="12" style="margin-bottom: 16px">
      <NTag v-if="isModelRunning" size="small" type="success">
        running
        <span class="config-badge">({{ currentRunningModel }})</span>
        <span class="status-wheel">⚙</span>
      </NTag>
    </NSpace>

    <!-- Start / Stop controls -->
    <NCard size="small" style="margin-bottom: 16px" title="Start / Stop Model">
      <NForm :show-label="true" label-placement="left" @submit.prevent="doAction('start')">
        <NSpace vertical :size="10">
          <NFormItem label="Model" :show-feedback="false">
            <NSelect v-model:value="actionName" :options="models.map(m => ({ label: `${m.name} (${formatBytes(m.size)})`, value: m.name }))" placeholder="Select model" filterable clearable tag />
          </NFormItem>
          <NFormItem label="Mode" :show-feedback="false">
            <NSelect v-model:value="actionMode" :options="modeOptions" />
          </NFormItem>
          <NSpace align="center" :size="16">
            <NSpace align="center" :size="8">
              <span style="font-size: 13px">LoRA</span>
              <NSwitch v-model:value="actionLora" size="small" />
            </NSpace>
            <NFormItem label="Options" :show-feedback="false" style="flex: 1; margin: 0">
              <NInput v-model:value="actionOptions" placeholder="--launcher torchrun -- --nproc_per_node=2" />
            </NFormItem>
            <NButton v-if="!isModelRunning" size="small" :loading="actionLoading" :disabled="!actionName?.trim()" attr-type="submit">Start</NButton>
            <NButton v-else size="small" :loading="actionLoading" @click="doAction('stop')">Stop</NButton>
          </NSpace>
        </NSpace>
      </NForm>
    </NCard>

    <!-- Models list -->
    <NSpace justify="space-between" align="center" style="margin-bottom: 8px">
      <span style="font-weight: 600; font-size: 14px">Models</span>
      <NSpace :size="8">
        <NUpload :show-file-list="false" :custom-request="() => {}" @change="handleUpload">
          <NButton size="small" :disabled="uploading" :loading="uploading">Upload Model</NButton>
        </NUpload>
        <NPopconfirm @positive-click="deleteAllModels">
          <template #trigger>
            <NButton size="small" class="btn-delete-outline" :disabled="!models.length || deletingAll" :loading="deletingAll">
              Delete All
            </NButton>
          </template>
          Delete all models?
        </NPopconfirm>
      </NSpace>
    </NSpace>
    <div v-if="uploading" class="upload-progress">
      <NProgress type="line" :percentage="uploadProgress" status="success" />
    </div>

    <NSpin :show="loading">
      <div v-if="models.length" class="list">
        <div v-for="model in models" :key="model.name" class="list-item">
          <span class="item-name">
            {{ model.name }} <span class="config-badge">({{ formatBytes(model.size) }})</span>
            <template v-if="modelStatuses[model.name]?.configName">
              <span class="config-badge">({{ configDisplayName(modelStatuses[model.name]?.configName) }})</span>
            </template>
          </span>
          <NSpace :size="4">
            <NTag size="small" :type="getModelStatusTagType(statusCategory(model.name))">
              {{ getModelStatusBadgeText(statusCategory(model.name)) }}
            </NTag>
            <NButton size="tiny" :loading="downloadingModel === model.name" :disabled="downloadingModel !== null" @click="downloadModelByName(model.name)">
              Download
            </NButton>
            <NPopconfirm @positive-click="deleteModel(model.name)">
              <template #trigger>
                <NButton size="tiny" class="btn-delete-outline">Delete</NButton>
              </template>
              Delete this model?
            </NPopconfirm>
          </NSpace>
        </div>
      </div>
      <div v-else class="empty-text">No models found</div>
    </NSpin>
  </div>
</template>

<style scoped>
.upload-progress {
  margin-bottom: 12px;
}
</style>

