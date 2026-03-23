<script setup lang="ts">
import { computed } from 'vue'
import { NConfigProvider, NMessageProvider, NDialogProvider, darkTheme } from 'naive-ui'
import { useThemeStore } from '@/stores/theme'
import DashboardLayout from '@/layouts/DashboardLayout.vue'

const themeStore = useThemeStore()
const naiveTheme = computed(() => (themeStore.isDark ? darkTheme : null))
const notifyDuration = 5000

</script>

<template>
  <NConfigProvider :theme="naiveTheme">
    <NMessageProvider :duration="notifyDuration">
      <NDialogProvider>
        <DashboardLayout />
      </NDialogProvider>
    </NMessageProvider>
  </NConfigProvider>
</template>
