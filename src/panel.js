import { computed, ref, reactive } from 'vue'

export const unread = item => !item.read && ['ready', 'failed'].includes(item.state)
export const active = item => ['queued', 'running'].includes(item.state)
const messages = {
  notify: 'Сообщение отложено.', search: 'Вопрос отправлен в ChatGPT.',
  ack: 'Отмечено как прочитанное.', cancel: 'Задача отменена.', delete: 'Запись удалена.'
}

export function createPanel(post) {
  const fleet = ref([])
  const selected = ref('')
  const current = computed(() => fleet.value.find(d => d.id === selected.value))
  const refreshing = ref(false)
  const error = ref('')
  let stopped = false

  async function request(device, command) {
    const revision = ++device.revision
    const data = await post('/api', { station: device.id, ...command })
    if (!Array.isArray(data?.items)) throw Error('Обновите список колонок.')
    if (!stopped && revision === device.revision) device.snapshot = data
  }

  async function refresh() {
    if (refreshing.value || stopped) return
    refreshing.value = true
    error.value = ''
    try {
      if (!fleet.value.length) {
        const devices = await post('/fleet')
        if (stopped) return
        fleet.value = devices.map(d => reactive({
          ...d, revision: 0, snapshot: null, busy: false, notice: '', failed: false,
          text: '', action: 'notify', last: null
        }))
        selected.value = (fleet.value.find(d => d.enabled) || fleet.value[0])?.id || ''
      }
      const todo = fleet.value.filter(d => d.enabled)
      async function worker() {
        while (todo.length && !stopped) {
          const d = todo.shift()
          if (d.busy) continue
          const revision = d.revision + 1
          try { await request(d, { action: 'list' }) }
          catch {
            if (!stopped && revision === d.revision) d.snapshot = { online: false, items: [] }
          }
        }
      }
      await Promise.all(Array.from({ length: Math.min(4, todo.length) }, worker))
    } catch {
      error.value = 'Не удалось загрузить список колонок. Попробуйте обновить его.'
    } finally { refreshing.value = false }
  }

  async function mutate(d, command) {
    if (stopped || d !== current.value || !d.snapshot?.available || d.busy) return
    d.busy = true
    d.notice = ''
    d.failed = false
    try {
      await request(d, command)
      if (command.text) {
        d.last = null
        d.text = ''
      }
      d.notice = messages[command.action]
    } catch (e) {
      d.failed = true
      d.notice = e.message
    } finally { d.busy = false }
  }

  function send(d) {
    if (d !== current.value || d.busy || !d.snapshot?.available) return
    const action = d.action
    const text = d.text.trim()
    if (!text || text.length > 650) return
    // Reuse the id if the station accepted a write but the response was lost.
    if (d.last?.text !== text || d.last.action !== action) {
      d.last = { action, text, id: crypto.randomUUID().replaceAll('-', '') }
    }
    return mutate(d, d.last)
  }

  function stop() { stopped = true }
  return { fleet, selected, current, refreshing, error, refresh, send, mutate, stop }
}
