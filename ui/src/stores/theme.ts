import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

const STORAGE_KEY = 'finep0d_theme'

export const useThemeStore = defineStore('theme', () => {
  const isDark = ref(loadPreference())

  function loadPreference(): boolean {
    try {
      const stored = localStorage.getItem(STORAGE_KEY)
      if (stored !== null) return stored === 'dark'
    } catch { }
    return window.matchMedia('(prefers-color-scheme: dark)').matches
  }

  function toggle() {
    isDark.value = !isDark.value
  }

  watch(isDark, (dark) => {
    localStorage.setItem(STORAGE_KEY, dark ? 'dark' : 'light')
    document.documentElement.classList.toggle('dark', dark)
  }, { immediate: true })

  return { isDark, toggle }
})
