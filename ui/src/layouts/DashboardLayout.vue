<script setup lang="ts">
import { NLayout, NLayoutSider, NLayoutContent, NSwitch, NSpace, NButton } from 'naive-ui'
import { ref } from 'vue'
import { useThemeStore } from '@/stores/theme'
import { useServerStore } from '@/stores/server'
import ServerList from '@/components/sidebar/ServerList.vue'
import DashboardView from '@/views/DashboardView.vue'
import WelcomeView from '@/views/WelcomeView.vue'

const themeStore = useThemeStore()
const serverStore = useServerStore()
const collapsed = ref(false)
</script>

<template>
  <NLayout has-sider style="height: 100vh">
    <NLayoutSider v-if="!collapsed" bordered :width="260" :native-scrollbar="false" content-style="padding: 16px; display: flex; flex-direction: column; height: 100%;">
      <div class="sidebar-header">
        <NSpace justify="space-between" align="center">
          <h2 class="logo">fineP0D</h2>
          <NButton size="tiny" quaternary @click="collapsed = true">
            ◀
          </NButton>
        </NSpace>
      </div>
      <div class="sidebar-body">
        <ServerList />
      </div>
      <div class="sidebar-footer">
        <NSpace align="center" justify="center" :size="8">
          <FontAwesomeIcon icon="sun" class="theme-label" />
          <NSwitch :value="themeStore.isDark" @update:value="themeStore.toggle()" size="small" />
          <FontAwesomeIcon icon="moon" class="theme-label" />
        </NSpace>
      </div>
    </NLayoutSider>
    <NLayoutContent :native-scrollbar="false" content-style="padding: 24px;">
      <NButton v-if="collapsed" size="small" style="margin-bottom: 12px" @click="collapsed = false"> 
        ▶ Servers
      </NButton>
      <DashboardView v-if="serverStore.selectedServer" />
      <WelcomeView v-else />
    </NLayoutContent>
  </NLayout>
</template>
