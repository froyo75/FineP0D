<script setup lang="ts">
import { NCard, NSpin, NEmpty, NButton, NSpace, useMessage } from 'naive-ui'
import { ref, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { fetchLogs, downloadLogFile, resetLogs } from '@/services/api'
import { useServerStore } from '@/stores/server'

const LOG_POLL_INTERVAL_MS = 15_000

const props = defineProps<{ refreshKey: number; active?: boolean }>()

const serverStore = useServerStore()
const message = useMessage()
const loading = ref(false)
const logDownloading = ref(false)
const logResetting = ref(false)
const logContent = ref<string | null>(null)
const logContainer = ref<HTMLElement | null>(null)
const autoRefreshPaused = ref(false)
const isPolling = ref(false)

let pollInterval: ReturnType<typeof setInterval> | null = null
let autoRefreshAbort: AbortController | null = null

async function loadLogs(options?: { respectPause?: boolean }) {
  if (!serverStore.selectedServer) return
  if (options?.respectPause && autoRefreshPaused.value) return

  if (options?.respectPause) {
    autoRefreshAbort?.abort()
    autoRefreshAbort = new AbortController()
  }

  loading.value = true
  try {
    logContent.value = await fetchLogs(options?.respectPause ? autoRefreshAbort?.signal : undefined)
    await nextTick()
    scrollToBottom()
  } catch (e) {
    if (e instanceof Error && e.name === 'CanceledError') return
    logContent.value = null
    message.error(e instanceof Error ? e.message : 'Failed to load logs')
  } finally {
    loading.value = false
  }
}

function startPolling() {
  stopPolling()
  if (!serverStore.selectedServer || autoRefreshPaused.value) return
  pollInterval = setInterval(loadLogs, LOG_POLL_INTERVAL_MS)
  isPolling.value = true
}

function stopPolling() {
  if (pollInterval) {
    clearInterval(pollInterval)
    pollInterval = null
  }
  autoRefreshAbort?.abort()
  autoRefreshAbort = null
  isPolling.value = false
}

function toggleAutoRefresh() {
  if (isPolling.value) {
    autoRefreshPaused.value = true
    stopPolling()
  } else {
    autoRefreshPaused.value = false
    if (props.active) startPolling()
  }
}

function onVisibilityChange() {
  if (document.visibilityState === 'visible' && props.active) {
    loadLogs({ respectPause: true })
  }
}

async function downloadLog() {
  logDownloading.value = true
  try {
    await downloadLogFile()
    message.success('Download started')
  } catch (e) {
    message.error(e instanceof Error ? e.message : 'Failed to download log')
  } finally {
    logDownloading.value = false
  }
}

async function resetLog() {
  if (!serverStore.selectedServer) return
  logResetting.value = true
  try {
    const res = await resetLogs()
    if (res.success) {
      message.success(res.message)
      logContent.value = ''
      await loadLogs()
    } else {
      message.error(res.message)
    }
  } catch (e) {
    message.error(e instanceof Error ? e.message : 'Failed to reset log')
  } finally {
    logResetting.value = false
  }
}

function scrollToBottom() {
  if (logContainer.value) {
    logContainer.value.scrollTop = logContainer.value.scrollHeight
  }
}

watch(() => serverStore.selectedId, (id) => { if (id) loadLogs() }, { immediate: true })
watch(() => props.refreshKey, () => {
  loadLogs({ respectPause: true })
})
watch(
  () => props.active,
  (isActive) => {
    if (isActive) {
      loadLogs({ respectPause: true })
      if (!autoRefreshPaused.value) startPolling()
    } else {
      stopPolling()
    }
  },
  { immediate: true }
)

onMounted(() => {
  document.addEventListener('visibilitychange', onVisibilityChange)
})

onUnmounted(() => {
  stopPolling()
  document.removeEventListener('visibilitychange', onVisibilityChange)
})
</script>

<template>
  <div>
    <NSpin :show="loading">
      <NCard v-if="logContent !== null" :content-style="{ padding: 0 }">
        <div ref="logContainer" class="log-viewer">
          <pre class="log-content">{{ logContent }}</pre>
        </div>
      </NCard>
      <NEmpty v-else-if="!loading" description="No logs available" />
    </NSpin>
    <NSpace justify="end" align="center" style="margin-top: 8px">
      <NButton size="small" :type="isPolling ? 'default' : 'default'" :disabled="!serverStore.selectedServer" @click="toggleAutoRefresh">
        {{ isPolling ? 'Stop' : 'Start' }} auto-refresh
      </NButton>
      <NButton size="small" :loading="logResetting" :disabled="!serverStore.selectedServer" @click="resetLog">
        Reset
      </NButton>
      <NButton size="small" :loading="logDownloading" :disabled="!serverStore.selectedServer" @click="downloadLog">
        Download
      </NButton>
    </NSpace>
  </div>
</template>
