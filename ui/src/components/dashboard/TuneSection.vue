<script setup lang="ts">
import {
  NButton,
  NSpace,
  NSpin,
  NTag,
  NUpload,
  NInput,
  NCard,
  NSelect,
  NForm,
  NFormItem,
  NPopconfirm,
  NModal,
  NProgress,
  useMessage,
  type UploadFileInfo,
  type SelectOption,
} from 'naive-ui'
import { ref, watch, computed } from 'vue'
import { listTunes, tuneAction, tuneStatus, uploadTune, listDatasets, fetchTuneConfigContent } from '@/services/api'
import { useServerStore } from '@/stores/server'
import type { DatasetFile } from '@/types'

const props = defineProps<{ refreshKey: number }>()

const serverStore = useServerStore()
const message = useMessage()
const loading = ref(false)
const tunes = ref<string[]>([])
const deletingAll = ref(false)
const currentStatus = ref<string | null>(null)
const currentConfigName = ref<string | null>(null)
const availableDatasets = ref<DatasetFile[]>([])

const startConfig = ref<string | null>(null)
const startDataset = ref('')
const startOptions = ref('')
const startLoading = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)

const resumeOptions = ref('')
const viewConfigModal = ref(false)
const viewConfigName = ref('')
const viewConfigContent = ref('')
const viewConfigLoading = ref(false)

const tuneOptions = computed<SelectOption[]>(() =>
  tunes.value.map((t) => ({ label: t, value: t })),
)

const datasetOptions = computed<SelectOption[]>(() =>
  availableDatasets.value.map((d) => ({ label: d.path, value: d.path })),
)

const statusText = computed(() => (currentStatus.value || '').toLowerCase())

const statusCategory = computed(() => {
  const s = statusText.value
  if (/error|failed|fail/.test(s)) return 'error'
  if (/running|online|active/.test(s)) return 'running'
  if (/finished|complete|done/.test(s)) return 'finished'
  if (/stopped|stop|idle|paused|killed/.test(s)) return 'stopped'
  return 'unknown'
})

const isTuneRunning = computed(() => statusCategory.value === 'running')
const isTuneStopped = computed(() => statusCategory.value === 'stopped')
const isTuneReady = computed(() => ['finished', 'stopped'].includes(statusCategory.value))

const statusTagType = computed(() => {
  switch (statusCategory.value) {
    case 'error': return 'error'
    case 'running':
    case 'finished': return 'success'
    case 'stopped': return 'warning'
    default: return 'default'
  }
})

const statusBadgeText = computed(() => {
  if (isTuneRunning.value) return 'running'
  if (isTuneReady.value) return 'ready'
  if (statusCategory.value === 'error') return 'error'
  return currentStatus.value || ''
})

function configDisplayName(name: string | null | undefined): string {
  if (!name) return ''
  return name.split('/').pop() || name
}

function isConfigCurrent(tune: string): boolean {
  const current = configDisplayName(currentConfigName.value)
  return current ? tune === current : false
}

async function fetchData() {
  loading.value = true
  try {
    const [tuneRes, dsRes, statusRes] = await Promise.all([
      listTunes(),
      listDatasets(),
      tuneStatus().catch(() => null),
    ])
    tunes.value = tuneRes.success && tuneRes.data ? tuneRes.data.configs : []
    availableDatasets.value = dsRes.success && dsRes.data ? dsRes.data.datasets : []
    currentStatus.value = statusRes?.message ?? null
    currentConfigName.value = statusRes?.data?.config_name ?? null
  } catch {
    message.error('Failed to load data')
  } finally {
    loading.value = false
  }
}

async function startTune() {
  if (!startConfig.value) {
    message.warning('Config is required')
    return
  }
  if (!startDataset.value?.trim()) {
    message.warning('Dataset is required')
    return
  }
  startLoading.value = true
  try {
    const res = await tuneAction({
      name: startConfig.value,
      action: 'start',
      dataset: startDataset.value.trim(),
      options: startOptions.value || undefined,
    })
    res.success ? message.success(res.message) : message.error(res.message)
    await fetchData()
  } catch {
    message.error('Failed to start tune')
  } finally {
    startLoading.value = false
  }
}

async function resumeTune() {
  try {
    const res = await tuneAction({
      action: 'resume',
      options: resumeOptions.value || undefined,
    })
    res.success ? message.success(res.message) : message.error(res.message)
    await fetchData()
  } catch {
    message.error('Failed to resume tune')
  }
}

async function stopTune() {
  try {
    const res = await tuneAction({ action: 'stop' })
    res.success ? message.success(res.message) : message.error(res.message)
    await fetchData()
  } catch {
    message.error('Failed to stop tune')
  }
}

async function deleteTune(name: string) {
  try {
    const res = await tuneAction({ name, action: 'delete' })
    res.success ? message.success(res.message) : message.error(res.message)
    await fetchData()
  } catch {
    message.error('Failed to delete tune')
  }
}

async function deleteAllTunes() {
  if (!tunes.value.length) return
  deletingAll.value = true
  const entries = [...tunes.value]
  let failed = 0
  for (const tune of entries) {
    try {
      const res = await tuneAction({ name: tune, action: 'delete' })
      if (!res.success) failed += 1
    } catch {
      failed += 1
    }
  }
  deletingAll.value = false
  if (failed === 0) message.success(`Deleted ${entries.length} config(s)`)
  else message.warning(`Deleted ${entries.length - failed}/${entries.length} config(s)`)
  await fetchData()
}

async function handleUpload({ file }: { file: UploadFileInfo }) {
  if (!file.file) return
  try {
    uploading.value = true
    uploadProgress.value = 0
    const res = await uploadTune(file.file, (p) => {
      uploadProgress.value = p
    })
    if (res.success) message.success(res.message)
    else message.error(res.message)
    await fetchData()
  } catch {
    message.error('Upload failed')
  } finally {
    uploading.value = false
    uploadProgress.value = 0
  }
}

async function openViewConfig(name: string) {
  viewConfigName.value = name
  viewConfigContent.value = ''
  viewConfigModal.value = true
  viewConfigLoading.value = true
  try {
    viewConfigContent.value = await fetchTuneConfigContent(name)
  } catch (e) {
    message.error(e instanceof Error ? e.message : 'Failed to load config')
    viewConfigModal.value = false
  } finally {
    viewConfigLoading.value = false
  }
}

watch(() => serverStore.selectedId, (id) => { if (id) fetchData() }, { immediate: true })
watch(() => props.refreshKey, fetchData)
</script>

<template>
  <div>
    <NSpace align="center" :size="12" style="margin-bottom: 16px">
      <NTag v-if="currentStatus !== null" size="small" :type="statusTagType">
        {{ statusBadgeText }}
        <template v-if="currentConfigName">
          <span class="config-badge">(last tune: {{ configDisplayName(currentConfigName) }})</span>
        </template>
        <span v-if="isTuneRunning" class="status-wheel">⚙</span>
      </NTag>
    </NSpace>

    <NCard size="small" style="margin-bottom: 12px" title="Start Training">
      <NForm :show-label="true" label-placement="left" @submit.prevent="startTune">
        <NSpace vertical :size="10">
          <NFormItem label="Config" required :show-feedback="false" style="margin: 0">
            <NSelect v-model:value="startConfig" :options="tuneOptions" placeholder="Select config" filterable clearable />
          </NFormItem>
          <NFormItem label="Dataset" required :show-feedback="false" style="margin: 0">
            <NSelect v-model:value="startDataset" :options="datasetOptions" placeholder="Select dataset" filterable clearable tag />
          </NFormItem>
          <NSpace align="center" :size="16">
            <NFormItem label="Options" :show-feedback="false" style="flex: 1; margin: 0">
              <NInput v-model:value="startOptions" placeholder="--launcher torchrun -- --nproc_per_node=2 --nnodes=1" />
            </NFormItem>
            <NSpace :size="8">
            <NButton v-if="!isTuneRunning" size="small" :loading="startLoading" :disabled="!startConfig || !startDataset?.trim()" attr-type="submit">
              Start
            </NButton><NButton v-else size="small" @click="stopTune">Stop</NButton>
            </NSpace>
          </NSpace>
        </NSpace>
      </NForm>
    </NCard>

    <NCard v-if="isTuneStopped" size="small" style="margin-bottom: 16px" title="Resume Training">
      <NForm :show-label="true" label-placement="left" @submit.prevent="resumeTune">
        <NSpace align="center" justify="space-between">
          <NFormItem label="Options" :show-feedback="false" style="flex: 1; margin: 0">
            <NInput v-model:value="resumeOptions" placeholder="--launcher torchrun -- --nproc_per_node=2 --nnodes=1" />
          </NFormItem>
          <NButton size="small" attr-type="submit">Resume</NButton>
        </NSpace>
      </NForm>
    </NCard>

    <NModal v-model:show="viewConfigModal" :mask-closable="true" preset="card" :title="`Config: ${viewConfigName}`" style="width: 640px; max-width: 90vw">
      <NSpin :show="viewConfigLoading">
        <pre v-if="viewConfigContent" style="max-height: 60vh; overflow: auto; font-size: 12px; margin: 0"><code>{{ viewConfigContent }}</code></pre>
      </NSpin>
    </NModal>

    <!-- Configs list -->
    <NSpace justify="space-between" align="center" style="margin-bottom: 8px">
      <span style="font-weight: 600; font-size: 14px">Configs</span>
      <NSpace :size="8">
        <NUpload :show-file-list="false" :custom-request="() => {}" @change="handleUpload">
          <NButton size="small" :disabled="uploading" :loading="uploading">Upload Config</NButton>
        </NUpload>
        <NPopconfirm @positive-click="deleteAllTunes">
          <template #trigger>
            <NButton size="small" class="btn-delete-outline" :disabled="!tunes.length || deletingAll" :loading="deletingAll">
              Delete All
            </NButton>
          </template>
          Delete all configs?
        </NPopconfirm>
      </NSpace>
    </NSpace>

    <div v-if="uploading" class="upload-progress">
      <NProgress type="line" :percentage="uploadProgress" status="success" />
    </div>

    <NSpin :show="loading">
      <div v-if="tunes.length" class="list">
        <div v-for="tune in tunes" :key="tune" class="list-item">
          <span class="item-name">{{ tune }}</span>
          <NSpace :size="4">
            <NTag v-if="isConfigCurrent(tune)" size="small" :type="statusTagType">
              {{ currentStatus }}
            </NTag>
            <NTag v-if="isConfigCurrent(tune) && isTuneStopped" size="small" type="info" @click="resumeTune" style="cursor: pointer">
              Resume
            </NTag>
            <NTag size="small" @click="openViewConfig(tune)" style="cursor: pointer">
              View
            </NTag>
            <NPopconfirm @positive-click="deleteTune(tune)">
              <template #trigger>
                <NButton size="small" class="btn-delete-outline">Delete</NButton>
              </template>
              Delete this config?
            </NPopconfirm>
          </NSpace>
        </div>
      </div>
      <div v-else class="empty-text">No configs found</div>
    </NSpin>
  </div>
</template>

<style scoped>
.upload-progress {
  margin-bottom: 12px;
}
</style>

