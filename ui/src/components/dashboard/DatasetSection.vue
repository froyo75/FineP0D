<script setup lang="ts">
import {
  NButton,
  NSpace,
  NSpin,
  NTag,
  NUpload,
  NInput,
  NProgress,
  NSwitch,
  NCard,
  NForm,
  NFormItem,
  NPopconfirm,
  useMessage,
  type UploadFileInfo,
} from 'naive-ui'
import { ref, watch } from 'vue'
import type { DatasetFile } from '@/types'
import { listDatasets, datasetAction, uploadDataset } from '@/services/api'
import { useServerStore } from '@/stores/server'

const props = defineProps<{ refreshKey: number }>()

const serverStore = useServerStore()
const message = useMessage()
const loading = ref(false)
const datasets = ref<DatasetFile[]>([])
const deletingAll = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)

const dlName = ref('')
const dlFromHf = ref(false)
const dlLoading = ref(false)

async function fetchDatasets() {
  loading.value = true
  try {
    const res = await listDatasets()
    datasets.value = res.success && res.data ? res.data.datasets : []
  } catch {
    message.error('Failed to load datasets')
  } finally {
    loading.value = false
  }
}

async function downloadDataset() {
  const name = dlName.value.trim()
  if (!name) {
    message.warning('Enter a dataset name or URL')
    return
  }
  dlLoading.value = true
  try {
    const res = await datasetAction({ name, action: 'download', from_hf: dlFromHf.value })
    if (res.success) {
      message.success(res.message)
      dlName.value = ''
      await fetchDatasets()
    } else {
      message.error(res.message)
    }
  } catch {
    message.error('Download failed')
  } finally {
    dlLoading.value = false
  }
}

async function deleteDataset(ds: DatasetFile) {
  try {
    const res = await datasetAction({ name: ds.path, action: 'delete', from_hf: ds.from_hf })
    if (res.success) {
      message.success(res.message)
    } else {
      message.error(res.message)
    }
    await fetchDatasets()
  } catch {
    message.error('Failed to delete dataset')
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

async function deleteAllDatasets() {
  if (!datasets.value.length) return
  deletingAll.value = true
  const entries = [...datasets.value]
  let failed = 0
  for (const ds of entries) {
    try {
      const res = await datasetAction({ name: ds.path, action: 'delete', from_hf: ds.from_hf })
      if (!res.success) failed += 1
    } catch {
      failed += 1
    }
  }
  deletingAll.value = false
  if (failed === 0) message.success(`Deleted ${entries.length} dataset(s)`)
  else message.warning(`Deleted ${entries.length - failed}/${entries.length} dataset(s)`)
  await fetchDatasets()
}

async function handleUpload({ file }: { file: UploadFileInfo }) {
  if (!file.file) return
  try {
    uploading.value = true
    uploadProgress.value = 0
    const res = await uploadDataset(file.file, (p) => {
      uploadProgress.value = p
    })
    if (res.success) message.success(res.message)
    else message.error(res.message)
    await fetchDatasets()
  } catch {
    message.error('Upload failed')
  } finally {
    uploading.value = false
    uploadProgress.value = 0
  }
}

watch(() => serverStore.selectedId, (id) => { if (id) fetchDatasets() }, { immediate: true })
watch(() => props.refreshKey, fetchDatasets)
</script>

<template>
  <div>
    <NSpace justify="space-between" align="center" style="margin-bottom: 16px">
      <NUpload :show-file-list="false" :custom-request="() => {}" @change="handleUpload">
        <NButton size="small" :disabled="uploading" :loading="uploading">Upload File</NButton>
      </NUpload>
      <NPopconfirm @positive-click="deleteAllDatasets">
        <template #trigger>
          <NButton size="small" class="btn-delete-outline" :disabled="!datasets.length || deletingAll" :loading="deletingAll">
            Delete All
          </NButton>
        </template>
        Delete all datasets?
      </NPopconfirm>
    </NSpace>

    <div v-if="uploading" class="upload-progress">
      <NProgress type="line" :percentage="uploadProgress" status="success" />
    </div>

    <NCard size="small" style="margin-bottom: 16px" title="Download Dataset">
      <NForm :show-label="true" label-placement="left" @submit.prevent="downloadDataset">
        <NSpace vertical :size="12">
          <NFormItem label="Name / URL" :show-feedback="false">
            <NInput v-model:value="dlName" placeholder="stanfordnlp/imdb  or  https://example.com/data.csv" />
          </NFormItem>
          <NSpace align="center" justify="space-between">
            <NSpace align="center" :size="8">
              <span style="font-size: 13px">From HuggingFace</span>
              <NSwitch v-model:value="dlFromHf" size="small" />
            </NSpace>
            <NButton type="primary" size="small" :loading="dlLoading" attr-type="submit">
              Download
            </NButton>
          </NSpace>
        </NSpace>
      </NForm>
    </NCard>
    
    <!-- Datasets list -->
    <NSpin :show="loading">
      <div v-if="datasets.length" class="list">
        <div v-for="ds in datasets" :key="ds.path" class="list-item">
          <span class="item-name">{{ ds.path }} <span class="config-badge">({{ formatBytes(ds.size) }})</span></span>
          <NSpace :size="8" align="center">
            <NTag v-if="ds.from_hf" size="small" type="warning">
              HuggingFace
            </NTag>
            <NPopconfirm @positive-click="deleteDataset(ds)">
              <template #trigger>
                <NButton size="small" class="btn-delete-outline">Delete</NButton>
              </template>
              Delete this dataset?
            </NPopconfirm>
          </NSpace>
        </div>
      </div>
      <div v-else class="empty-text">No datasets found</div>
    </NSpin>
  </div>
</template>

<style scoped>
.upload-progress {
  margin-bottom: 16px;
}
</style>

