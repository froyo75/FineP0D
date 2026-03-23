<script setup lang="ts">
import { NTabs, NTabPane, NButton, NSpace, useMessage } from 'naive-ui'
import { ref, watch, onMounted, onUnmounted } from 'vue'
import { useServerStore } from '@/stores/server'
import { connectNotifyWebSocket, type NotifyPayload } from '@/services/websocket'
import TuneSection from '@/components/dashboard/TuneSection.vue'
import DatasetSection from '@/components/dashboard/DatasetSection.vue'
import ModelSection from '@/components/dashboard/ModelSection.vue'
import LogSection from '@/components/dashboard/LogSection.vue'

const serverStore = useServerStore()
const message = useMessage()
const activeTab = ref('tune')
const refreshKey = ref(0)
let disconnectWs: (() => void) | null = null

function refresh() {
  refreshKey.value++
}

function onNotify({ mode, message: msg, type }: NotifyPayload) {
  message[type](msg ? msg.charAt(0).toUpperCase() + msg.slice(1) : msg)
  if (/^(tune|resume)$/i.test(mode)) refresh()
  if (/^(inference|evaluate)$/i.test(mode)) refresh()
}

function connectWs() {
  const server = serverStore.selectedServer
  const id = serverStore.selectedId
  if (!server || !id) return
  const key = serverStore.getSessionKey(id)
  disconnectWs?.()
  disconnectWs = connectNotifyWebSocket(server.url, key, onNotify)
}

watch(() => serverStore.selectedId, connectWs)
watch(() => serverStore.refreshTrigger, () => {
  refresh()
  connectWs()
})
onMounted(connectWs)
onUnmounted(() => { disconnectWs?.() })
</script>

<template>
  <div class="dashboard">
    <NSpace justify="space-between" align="center" class="dashboard-header">
      <div>
        <h2 style="margin: 0">{{ serverStore.selectedServer!.name }}</h2>
        <span class="dashboard-server-url">{{ serverStore.selectedServer!.url }}</span>
      </div>
      <NButton size="small" @click="refresh">
        Refresh
      </NButton>
    </NSpace>

    <NTabs v-model:value="activeTab" type="line" animated>
      <NTabPane name="tune" tab="Tune">
        <TuneSection :refresh-key="refreshKey" />
      </NTabPane>
      <NTabPane name="datasets" tab="Datasets">
        <DatasetSection :refresh-key="refreshKey" />
      </NTabPane>
      <NTabPane name="models" tab="Models">
        <ModelSection :refresh-key="refreshKey" />
      </NTabPane>
      <NTabPane name="logs" tab="Logs">
        <LogSection :refresh-key="refreshKey" :active="activeTab === 'logs'" />
      </NTabPane>
    </NTabs>
  </div>
</template>
