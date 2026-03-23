import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Server } from '@/types'
import { checkHealth, setBaseURL } from '@/services/api'

const SERVERS_KEY = 'fineP0D_servers'
const SESSION_KEYS_KEY = 'fineP0D_session_keys'
const HEALTH_POLL_INTERVAL_MS = 30_000

export const useServerStore = defineStore('server', () => {
  const servers = ref<Server[]>(loadServers())
  const selectedId = ref<string | null>(null)
  const refreshTrigger = ref(0)

  const selectedServer = computed(() =>
    servers.value.find((s) => s.id === selectedId.value) ?? null,
  )

  function loadServers(): Server[] {
    try {
      const raw = localStorage.getItem(SERVERS_KEY)
      return raw ? JSON.parse(raw) : []
    } catch {
      return []
    }
  }

  function persistServers() {
    localStorage.setItem(SERVERS_KEY, JSON.stringify(servers.value))
  }

  function getSessionKey(id: string): string {
    try {
      const raw = sessionStorage.getItem(SESSION_KEYS_KEY)
      const map: Record<string, string> = raw ? JSON.parse(raw) : {}
      return map[id] ?? ''
    } catch {
      return ''
    }
  }

  function setSessionKey(id: string, key: string) {
    try {
      const raw = sessionStorage.getItem(SESSION_KEYS_KEY)
      const map: Record<string, string> = raw ? JSON.parse(raw) : {}
      if (key) {
        map[id] = key
      } else {
        delete map[id]
      }
      sessionStorage.setItem(SESSION_KEYS_KEY, JSON.stringify(map))
    } catch { }
  }

  function removeSessionKey(id: string) {
    try {
      const raw = sessionStorage.getItem(SESSION_KEYS_KEY)
      const map: Record<string, string> = raw ? JSON.parse(raw) : {}
      delete map[id]
      sessionStorage.setItem(SESSION_KEYS_KEY, JSON.stringify(map))
    } catch { }
  }

  function addServer(name: string, url: string, sessionKey: string) {
    const normalized = url.replace(/\/+$/, '')
    const server: Server = {
      id: crypto.randomUUID(),
      name,
      url: normalized,
      status: 'checking',
    }
    servers.value.push(server)
    persistServers()
    if (sessionKey) setSessionKey(server.id, sessionKey)
    refreshStatus(server.id)
    startHealthPolling()
  }

  function updateServer(id: string, name: string, url: string, sessionKey: string) {
    const server = servers.value.find((s) => s.id === id)
    if (!server) return
    server.name = name
    server.url = url.replace(/\/+$/, '')
    persistServers()
    if (sessionKey) setSessionKey(id, sessionKey)
    setBaseURL(server.url, getSessionKey(id))
    refreshStatus(id)
    if (selectedId.value === id) refreshTrigger.value++
  }

  function removeServer(id: string) {
    servers.value = servers.value.filter((s) => s.id !== id)
    if (selectedId.value === id) {
      selectedId.value = null
    }
    removeSessionKey(id)
    persistServers()
  }

  async function selectServer(id: string) {
    const server = servers.value.find((s) => s.id === id)
    if (!server) return
    selectedId.value = id
    setBaseURL(server.url, getSessionKey(id))
    await refreshStatus(id)
  }

  async function refreshStatus(id: string, showChecking = true) {
    const server = servers.value.find((s) => s.id === id)
    if (!server) return
    if (showChecking) server.status = 'checking'
    const reachable = await checkHealth(server.url)
    server.status = reachable ? 'online' : 'offline'
    persistServers()
  }

  async function refreshAll() {
    await Promise.all(servers.value.map((s) => refreshStatus(s.id)))
  }

  let healthPollTimer: ReturnType<typeof setInterval> | null = null

  function startHealthPolling() {
    if (healthPollTimer) return
    healthPollTimer = setInterval(() => {
      if (servers.value.length > 0) {
        servers.value.forEach((s) => refreshStatus(s.id, false))
      }
    }, HEALTH_POLL_INTERVAL_MS)
  }

  function stopHealthPolling() {
    if (healthPollTimer) {
      clearInterval(healthPollTimer)
      healthPollTimer = null
    }
  }

  if (servers.value.length > 0) startHealthPolling()

  return {
    servers,
    selectedId,
    selectedServer,
    refreshTrigger,
    getSessionKey,
    addServer,
    updateServer,
    removeServer,
    selectServer,
    refreshStatus,
    refreshAll,
    startHealthPolling,
    stopHealthPolling,
  }
})
