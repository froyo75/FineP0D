<script setup lang="ts">
import { NModal, NCard, NForm, NFormItem, NInput, NButton, NSpace, useMessage } from 'naive-ui'
import { ref, watch } from 'vue'
import { useServerStore } from '@/stores/server'
import type { Server } from '@/types'

const props = defineProps<{ show: boolean; editServer?: Server | null }>()
const emit = defineEmits<{ 'update:show': [value: boolean] }>()

const serverStore = useServerStore()
const message = useMessage()

const name = ref('')
const url = ref('')
const sessionKey = ref('')

watch(
  () => props.show,
  (open) => {
    if (open && props.editServer) {
      name.value = props.editServer.name
      url.value = props.editServer.url
      sessionKey.value = ''
    } else if (open) {
      name.value = ''
      url.value = ''
      sessionKey.value = ''
    }
  },
)

function close() {
  emit('update:show', false)
}

function submit() {
  const trimmedName = name.value.trim()
  const trimmedUrl = url.value.trim()
  const trimmedKey = sessionKey.value.trim()

  if (!trimmedName || !trimmedUrl) {
    message.warning('Name and URL are required')
    return
  }

  try {
    new URL(trimmedUrl)
  } catch {
    message.error('Please enter a valid URL (e.g. http://127.0.0.1:8000)')
    return
  }

  if (props.editServer) {
    serverStore.updateServer(props.editServer.id, trimmedName, trimmedUrl, trimmedKey)
    message.success(`Server "${trimmedName}" updated`)
  } else {
    serverStore.addServer(trimmedName, trimmedUrl, trimmedKey)
    message.success(`Server "${trimmedName}" added`)
  }
  close()
}

</script>

<template>
  <NModal :show="show" @update:show="emit('update:show', $event)">
    <NCard :title="editServer ? 'Edit Server' : 'Add fineP0D Server'" style="width: 420px" :bordered="false" role="dialog">
      <NForm @submit.prevent="submit">
        <NFormItem label="Name" required>
          <NInput v-model:value="name" placeholder="My GPU Server" />
        </NFormItem>
        <NFormItem label="URL" required>
          <NInput v-model:value="url" placeholder="http://127.0.0.1:8000" />
        </NFormItem>
        <NFormItem label="Session Key">
          <NInput v-model:value="sessionKey" placeholder="xxxxxxxxxxxxxxxxxxxx" type="password" show-password-on="click" />
        </NFormItem>
        <NSpace justify="end">
          <NButton @click="close">Cancel</NButton>
          <NButton type="primary" attr-type="submit">{{ editServer ? 'Save' : 'Connect' }}</NButton>
        </NSpace>
      </NForm>
    </NCard>
  </NModal>
</template>
