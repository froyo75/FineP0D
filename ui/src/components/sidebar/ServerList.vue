<script setup lang="ts">
import { NButton, NTag, NSpace, NEmpty, NPopconfirm, NTooltip } from 'naive-ui'
import { useServerStore } from '@/stores/server'
import { ref, watch } from 'vue'
import type { Server } from '@/types'
import ServerAddDialog from './ServerAddDialog.vue'

const serverStore = useServerStore()
const showDialog = ref(false)
const editingServer = ref<Server | null>(null)

watch(showDialog, (open) => { if (!open) editingServer.value = null })

function statusType(status: string): 'success' | 'error' | 'warning' {
  if (status === 'online') return 'success'
  if (status === 'offline') return 'error'
  return 'warning'
}

async function onSelect(id: string) {
  await serverStore.selectServer(id)
}

function onEdit(server: Server) {
  editingServer.value = server
  showDialog.value = true
}

function onRemove(id: string) {
  serverStore.removeServer(id)
}
</script>

<template>
  <div class="server-list">
    <NSpace justify="space-between" align="center" style="margin-bottom: 12px">
      <span class="section-title">Servers</span>
      <NButton size="small" type="primary" @click="showDialog = true">
        + Add
      </NButton>
    </NSpace>

    <div v-if="serverStore.servers.length">
      <NTooltip v-for="server in serverStore.servers" :key="server.id" placement="right" :delay="400">
        <template #trigger>
          <div :class="{ 'is-selected': server.id === serverStore.selectedId }" @click="onSelect(server.id)">
        <div class="server-row">
          <NTag :type="statusType(server.status)" size="small" round>
            {{ server.status }}
          </NTag>
          <div class="server-info">
            <div class="server-name">{{ server.name }}</div>
            <div class="server-url">{{ server.url }}</div>
          </div>
          <NButton size="tiny" @click.stop="onEdit(server)">✎</NButton>
          <NPopconfirm @positive-click.stop="onRemove(server.id)">
            <template #trigger>
              <NButton size="tiny" class="btn-delete-outline" @click.stop> 
                ✕
              </NButton>
            </template>
            Remove this server?
          </NPopconfirm>
        </div>
          </div>
        </template>
        {{ server.url }}
      </NTooltip>
    </div>

    <NEmpty v-else description="No servers added" style="margin-top: 32px" />

    <ServerAddDialog v-model:show="showDialog" :edit-server="editingServer" />
  </div>
</template>
