<script setup lang="ts">
import { NEmpty, NButton } from 'naive-ui'
import { ref } from 'vue'
import ServerAddDialog from '@/components/sidebar/ServerAddDialog.vue'

const showAdd = ref(false)
</script>

<template>
  <div class="welcome">
    <NEmpty description="No server selected" size="huge">
      <template #extra>
        <p class="hint">Add a fineP0D server from the sidebar or click below to get started.</p>
        <NButton type="primary" @click="showAdd = true">
          Add Server
        </NButton>
      </template>
    </NEmpty>
    <ServerAddDialog v-model:show="showAdd" />
  </div>
</template>
