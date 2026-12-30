<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { WlButton, WlInput, WlSegmented, WlTag } from 'legato-ui'
import Header from './Header.vue'
import { post } from './api.js'
import { createPanel, unread, active } from './panel.js'
import { useProfiles, labels } from './profiles.js'
import { getModel, isMidiHero, resolveSpeakerModel, MODEL_IDS } from './models.js'
import { lang, tr } from './preferences-ui.js'
import Insights from './Insights.vue'
import Signals from './Signals.vue'
import Preferences from './Preferences.vue'
import Storage from './Storage.vue'
import Journal from './Journal.vue'
import Operations from './Operations.vue'
import ModelsCatalog from './ModelsCatalog.vue'
import SevenSegment from './SevenSegment.vue'

const { fleet, selected, current: d, error, refreshing, refresh: devices, send, mutate, stop } = createPanel(post)
const { values, pending: change, busy: saving, feedback, choose, save, load } = useProfiles(post)

const profileOptions = computed(() => [
  { label: tr('Взрослый', 'Adult'), value: 'adult' },
  { label: tr('Детский', 'Child'), value: 'child' },
])

// Четыре верхних разреза и вложенные подвкладки внутри каждого.
const GROUPS = Object.freeze([
  Object.freeze({
    id: 'air',
    ru: 'Эфир',
    en: 'On Air',
    tabs: Object.freeze([
      Object.freeze({ id: 'control', ru: 'Очередь', en: 'Queue' }),
      Object.freeze({ id: 'reminders', ru: 'Напоминания', en: 'Reminders' }),
      Object.freeze({ id: 'pager', ru: 'Пейджер', en: 'Pager' }),
    ]),
  }),
  Object.freeze({
    id: 'speaker',
    ru: 'Колонка',
    en: 'Speaker',
    tabs: Object.freeze([
      Object.freeze({ id: 'signals', ru: 'Свет и часы', en: 'Light and clock' }),
      Object.freeze({ id: 'preferences', ru: 'Голос и звук', en: 'Voice and sound' }),
      Object.freeze({ id: 'profile', ru: 'Профиль', en: 'Profile' }),
    ]),
  }),
  Object.freeze({
    id: 'journals',
    ru: 'Журналы',
    en: 'Journals',
    tabs: Object.freeze([
      Object.freeze({ id: 'logs', ru: 'Реплики и события', en: 'Turns and logs' }),
      Object.freeze({ id: 'insights', ru: 'Статистика и музыка', en: 'Statistics and music' }),
    ]),
  }),
  Object.freeze({
    id: 'system',
    ru: 'Система',
    en: 'System',
    tabs: Object.freeze([
      Object.freeze({ id: 'services', ru: 'Службы и память', en: 'Services and storage' }),
      Object.freeze({ id: 'feeds', ru: 'Новости', en: 'News' }),
      Object.freeze({ id: 'models', ru: 'Модели', en: 'Models' }),
    ]),
  }),
])

const SUBTAB_DEFAULTS = Object.freeze({ air: 'control', speaker: 'signals', journals: 'logs', system: 'services' })

const topTab = ref('air')
const subTabByGroup = ref({ ...SUBTAB_DEFAULTS })

const group = computed(() => GROUPS.find(item => item.id === topTab.value) || GROUPS[0])
const tabs = computed(() => group.value.tabs)

const mode = computed({
  get: () => {
    const current = subTabByGroup.value[topTab.value]
    return tabs.value.some(tab => tab.id === current) ? current : tabs.value[0].id
  },
  set: value => {
    if (tabs.value.some(tab => tab.id === value)) subTabByGroup.value[topTab.value] = value
  },
})

function selectGroup(id) {
  if (!GROUPS.some(item => item.id === id)) return
  topTab.value = id
}

function selectSub(value) {
  if (!tabs.value.some(tab => tab.id === value)) return
  subTabByGroup.value[topTab.value] = value
}

// Переключатель колонок в шапке.
const fleetOpen = ref(false)
const fleetRef = ref(null)
const pillRef = ref(null)

function toggleFleet() {
  fleetOpen.value = !fleetOpen.value
}

function pickStation(id) {
  selected.value = id
  fleetOpen.value = false
}

function isInside(target, el) {
  if (!el) return false
  if (target === el) return true
  if (typeof el.contains === 'function' && target instanceof Node) return el.contains(target)
  return false
}

function onFleetPointerDown(event) {
  if (!fleetOpen.value) return
  if (isInside(event.target, fleetRef.value)) return
  if (isInside(event.target, pillRef.value)) return
  fleetOpen.value = false
}

function onFleetKeydown(event) {
  if (!fleetOpen.value || event.key !== 'Escape') return
  fleetOpen.value = false
  const node = pillRef.value
  if (node && typeof node.focus === 'function') node.focus()
}

function refresh() { devices(); load() }

watch(selected, () => { if (!saving.value) change.value = null })

const modes = computed(() => [
  { label: tr('Сообщение', 'Message'), value: 'notify' },
  { label: tr('Фоновый поиск', 'Background search'), value: 'search' },
])
const searching = computed(() => d.value?.action === 'search')
const light = computed(() => lang.value === 'en'
  ? { on: 'Nightlight on', off: 'Ring off', other: 'Ring busy', unknown: 'Ring state unknown' }
  : { on: 'Ночник включен', off: 'Кольцо выключено', other: 'Кольцо занято', unknown: 'Состояние кольца неизвестно' })
const states = computed(() => lang.value === 'en'
  ? { queued: 'Queued', running: 'Running', failed: 'Error', canceled: 'Canceled' }
  : { queued: 'В очереди', running: 'Выполняется', failed: 'Ошибка', canceled: 'Отменено' })
const when = computed(() => new Intl.DateTimeFormat(lang.value === 'en' ? 'en-US' : 'ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }))
const hhmm = computed(() => new Intl.DateTimeFormat(lang.value === 'en' ? 'en-US' : 'ru-RU', { hour: '2-digit', minute: '2-digit' }))
const clockText = ref(hhmm.value.format(new Date()))
const clockPreviewText = computed(() => clockText.value)

function tickClock() { clockText.value = hhmm.value.format(new Date()) }
watch(lang, tickClock)

const count = device => device.snapshot?.items?.filter(unread).length || 0
const pillUnread = computed(() => d.value ? count(d.value) : 0)
const status = device => !device.enabled ? tr('Не подключена', 'Not connected') : !device.snapshot ? tr('Подключение', 'Connecting') : device.snapshot.online ? tr('В сети', 'Online') : tr('Нет связи', 'Offline')
const wakeWord = computed(() => d.value?.wake_word || 'Алиса')

const modelOverrides = ref({})
const activeModel = computed(() => getModel(resolveSpeakerModel(d.value, modelOverrides.value)))

const studioLightClass = computed(() => ({
  'studio-lit': d.value?.snapshot?.light === 'on',
  'studio-busy': d.value?.snapshot?.light === 'other',
  'studio-off': d.value?.snapshot?.light === 'off',
  'studio-muted': d.value ? !d.value.snapshot?.online : true,
}))

const chosenProfile = computed(() => {
  if (!d.value) return null
  if (change.value?.station === d.value.id) return change.value.profile
  return values.value[d.value.id]?.profile || null
})

function onModelOverride(event) {
  if (!d.value) return
  const value = event?.target?.value
  if (!value) return
  modelOverrides.value = { ...modelOverrides.value, [d.value.id]: value }
}

function previewModel(modelId) {
  if (!d.value || !modelId) return
  modelOverrides.value = { ...modelOverrides.value, [d.value.id]: modelId }
  topTab.value = 'speaker'
  subTabByGroup.value.speaker = 'signals'
}

const groups = computed(() => {
  const items = [...(d.value?.snapshot?.items || [])].sort((a, b) => b.created - a.created)
  return [
    { name: tr('Входящие', 'Inbox'), items: items.filter(unread), empty: tr('Новых сообщений нет.', 'No new messages.') },
    { name: tr('Фоновые задачи', 'Background tasks'), items: items.filter(active), empty: tr('Нет активных задач.', 'No active tasks.') },
    { name: tr('История', 'History'), items: items.filter(i => i.read) },
  ].filter(g => g.items.length || g.empty)
})

const pending = ref(null)
let lastItem

watch(selected, () => { pending.value = null })

function confirmDelete(item) {
  pending.value = item?.id || null
  nextTick(() => document.getElementById(item ? 'keep' : 'delete-' + lastItem)?.focus())
  if (item) lastItem = item.id
}

function remove(device, item) {
  if (pending.value !== item.id) return
  pending.value = null
  mutate(device, { action: 'delete', id: item.id })
}

const leaving = ref(false)

async function logout() {
  if (leaving.value) return
  leaving.value = true
  try {
    await post('/logout')
    stop()
    location.replace('/')
  } catch {
    error.value = tr('Не удалось выйти. Попробуйте еще раз.', 'Could not sign out. Try again.')
    leaving.value = false
  }
}

let timer
let clockTimer

function poll() {
  if (!document.hidden) {
    tickClock()
    refresh()
  }
}

onMounted(() => {
  refresh()
  tickClock()
  timer = setInterval(poll, 15000)
  clockTimer = setInterval(tickClock, 30000)
  document.addEventListener('visibilitychange', poll)
  document.addEventListener('pointerdown', onFleetPointerDown, true)
  document.addEventListener('keydown', onFleetKeydown, true)
})

onUnmounted(() => {
  clearInterval(timer)
  clearInterval(clockTimer)
  document.removeEventListener('visibilitychange', poll)
  document.removeEventListener('pointerdown', onFleetPointerDown, true)
  document.removeEventListener('keydown', onFleetKeydown, true)
  stop()
})
</script>

<template>
  <Header>
    <template #nav>
      <nav id="nav" class="top-nav" :aria-label="tr('Разделы панели', 'Panel sections')">
        <button
          v-for="g in GROUPS"
          :key="g.id"
          type="button"
          class="nav-pill"
          :class="{ 'nav-pill-on': topTab === g.id }"
          :aria-pressed="topTab === g.id"
          @click="selectGroup(g.id)"
        >
          <span class="nav-ico" :class="'ico-' + g.id" aria-hidden="true"></span>
          <span>{{ tr(g.ru, g.en) }}</span>
        </button>
      </nav>
    </template>

    <template #before>
      <button
        ref="pillRef"
        type="button"
        class="speaker-pill"
        :aria-haspopup="true"
        :aria-expanded="fleetOpen"
        aria-controls="fleet-pop"
        :aria-label="tr('Активная колонка', 'Active speaker')"
        @click="toggleFleet"
      >
        <span
          class="dot"
          :class="{
            online: d?.snapshot?.online,
            offline: d && d.enabled && d.snapshot && !d.snapshot.online,
          }"
        ></span>
        <img v-if="d" class="pill-thumb" :src="activeModel.asset" width="22" height="22" alt="">
        <span v-else class="pill-thumb pill-thumb-dot" aria-hidden="true"></span>
        <span class="pill-label">{{ d?.label || tr('Колонка не выбрана', 'No speaker') }}</span>
        <span v-if="pillUnread" class="counter" :aria-label="tr('Непрочитанных ', 'Unread ') + pillUnread">{{ pillUnread }}</span>
      </button>

      <WlButton
        id="refresh"
        size="sm"
        :loading="refreshing"
        :disabled="refreshing"
        :aria-label="tr('Обновить', 'Refresh')"
        @click="refresh"
      >
        <template #icon><span class="ico ico-refresh" aria-hidden="true"></span></template>
        <span class="refresh-title">{{ tr('Обновить', 'Refresh') }}</span>
      </WlButton>
    </template>

    <WlButton id="signout" size="sm" :disabled="leaving" @click="logout">{{ tr('Выйти', 'Sign out') }}</WlButton>
  </Header>

  <main class="wrap dashboard">
    <p v-if="error" class="global-error" role="alert">{{ error }}</p>

    <div
      id="fleet-pop"
      ref="fleetRef"
      v-show="fleetOpen"
      class="pop fleet-pop"
      role="group"
      :aria-label="tr('Колонки', 'Speakers')"
    >
      <h2 class="pop-title">{{ tr('Колонки', 'Speakers') }}</h2>
      <div class="devices">
        <button
          v-for="unit in fleet"
          :id="'slot-' + unit.id"
          :key="unit.id"
          type="button"
          class="device"
          :aria-pressed="selected === unit.id"
          @click="pickStation(unit.id)"
        >
          <img class="device-thumb" :src="getModel(resolveSpeakerModel(unit, modelOverrides)).asset" width="32" height="32" alt="">
          <span class="dot" :class="{ online: unit.snapshot?.online, offline: unit.enabled && unit.snapshot && !unit.snapshot.online }"></span>
          <span class="name">{{ unit.label }}<small>{{ status(unit) }}</small>
            <small v-if="unit.enabled" class="profile-label">{{ labels[values[unit.id]?.profile] || tr('Профиль недоступен', 'No profile') }}</small>
          </span>
          <span v-if="count(unit)" class="counter" :aria-label="tr('Непрочитанных ', 'Unread ') + count(unit)">{{ count(unit) }}</span>
        </button>
      </div>
      <details class="overview">
        <summary>{{ tr('Состояние всех колонок', 'Status of every speaker') }}</summary>
        <div v-for="unit in fleet" :key="unit.id">
          <strong>{{ unit.label }}</strong> · {{ status(unit) }}
          <p v-if="unit.enabled">{{ labels[values[unit.id]?.profile] || tr('Профиль недоступен', 'No profile') }}</p>
          <template v-if="unit.snapshot?.online">
            <p>{{ tr('Мост', 'Bridge') }} {{ unit.snapshot.version }}</p>
            <p v-if="unit.snapshot.hardware" :class="{ danger: !unit.snapshot.healthy }">{{ tr('Устройство', 'Device') }} {{ unit.snapshot.hardware }}{{ unit.snapshot.healthy ? '' : tr(' (сбой)', ' (fault)') }}</p>
            <p v-else>{{ tr('Нет данных об устройстве', 'No device data') }}</p>
            <p v-if="unit.snapshot.light">{{ light[unit.snapshot.light] || light.unknown }}</p>
          </template>
        </div>
      </details>
    </div>

    <section v-if="d" :key="d.id" class="workspace" aria-labelledby="device-title">
      <div v-if="topTab === 'air'" class="hero">
        <div class="hero-copy">
          <h1 id="device-title" class="hero-title">{{ d.label }}</h1>
          <div class="hero-tags">
            <WlTag size="sm" :color="d.snapshot?.online ? 'green' : 'gray'">{{ status(d) }}</WlTag>
            <WlTag size="sm" color="gray">{{ activeModel.name[lang] }}</WlTag>
            <WlTag v-if="values[d.id]" size="sm" color="gray">{{ labels[values[d.id].profile] || tr('Профиль недоступен', 'No profile') }}</WlTag>
          </div>
          <div v-if="d.snapshot?.online" class="details">
            <span>{{ tr('Мост', 'Bridge') }} <code>{{ d.snapshot.version }}</code></span>
            <span v-if="d.snapshot.hardware" :class="{ danger: !d.snapshot.healthy }">{{ tr('Устройство', 'Device') }} <code>{{ d.snapshot.hardware }}</code>{{ d.snapshot.healthy ? '' : tr(' (сбой)', ' (fault)') }}</span>
            <span v-else>{{ tr('Нет данных об устройстве', 'No device data') }}</span>
            <span v-if="d.snapshot.light" :class="{ lit: d.snapshot.light === 'on' }">{{ light[d.snapshot.light] || light.unknown }}</span>
          </div>
        </div>
        <div class="shelf" aria-hidden="true">
          <template v-if="isMidiHero(activeModel.id)">
            <img class="shelf-ceramic" src="/assets/hero-midi-ceramic.webp" width="520" height="200" alt="">
            <img class="shelf-dusk" src="/assets/hero-midi-dusk.webp" width="520" height="200" alt="">
          </template>
          <div v-else class="shelf-composite">
            <img class="shelf-ceramic" src="/assets/backdrop-ceramic.webp" width="520" height="200" alt="">
            <img class="shelf-dusk" src="/assets/backdrop-dusk.webp" width="520" height="200" alt="">
            <img class="shelf-model" :src="activeModel.asset" :alt="activeModel.name[lang]" width="180" height="180">
          </div>
        </div>
      </div>

      <div v-else class="page-head">
        <div class="heading">
          <h1 id="device-title" class="page-title">{{ d.label }}</h1>
          <WlTag size="sm" :color="d.snapshot?.online ? 'green' : 'gray'">{{ status(d) }}</WlTag>
          <span class="badge">{{ activeModel.name[lang] }}</span>
          <span v-if="values[d.id]" class="badge">{{ labels[values[d.id].profile] || tr('Профиль недоступен', 'No profile') }}</span>
        </div>
        <div v-if="d.snapshot?.online" class="details details-compact">
          <span>{{ tr('Мост', 'Bridge') }} <code>{{ d.snapshot.version }}</code></span>
          <span v-if="d.snapshot.hardware" :class="{ danger: !d.snapshot.healthy }">{{ tr('Устройство', 'Device') }} <code>{{ d.snapshot.hardware }}</code>{{ d.snapshot.healthy ? '' : tr(' (сбой)', ' (fault)') }}</span>
          <span v-else>{{ tr('Нет данных об устройстве', 'No device data') }}</span>
          <span v-if="d.snapshot.light" :class="{ lit: d.snapshot.light === 'on' }">{{ light[d.snapshot.light] || light.unknown }}</span>
        </div>
      </div>

      <div v-if="d.enabled" class="subtabs" role="group" :aria-label="tr('Раздел', 'Section')">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          :id="'section-' + tab.id"
          type="button"
          class="subtab"
          :class="{ 'subtab-on': mode === tab.id }"
          :aria-pressed="mode === tab.id"
          @click="selectSub(tab.id)"
        >{{ tr(tab.ru, tab.en) }}</button>
      </div>

      <p v-if="!d.enabled" class="card placeholder">{{ tr('Колонка пока не подключена к панели.', 'Speaker is not connected to the panel yet.') }}</p>

      <template v-else-if="topTab === 'air' && mode === 'control'">
        <template v-if="d.snapshot?.online">
          <form v-if="d.snapshot.available" class="card compose" id="compose" @submit.prevent="send(d)">
            <WlSegmented v-model="d.action" :aria-label="tr('Действие', 'Action')" :options="modes" :disabled="d.busy" :animated-indicator="false"/>
            <div class="entry">
              <WlInput
                id="text"
                v-model="d.text"
                :disabled="d.busy"
                :placeholder="searching ? tr('Что найти в интернете?', 'What to search for?') : tr('Текст для колонки', 'Text for the speaker')"
                :aria-label="searching ? tr('Вопрос для ChatGPT', 'Question for ChatGPT') : tr('Текст сообщения', 'Message text')"
                required
                maxlength="650"
                autocomplete="off"
                aria-describedby="hint"
              />
              <WlButton id="submit" class="cta" variant="primary" type="submit" :loading="d.busy" :disabled="d.busy || !d.text.trim()">
                {{ searching ? tr('Найти', 'Search') : tr('Отложить', 'Queue') }}
              </WlButton>
            </div>
            <p id="hint" class="help">{{ searching ? tr('Вопрос получит ChatGPT. Не указывайте личные данные.', 'ChatGPT will answer. Do not include personal data.') : tr('Колонка прочитает сообщение по просьбе. Его могут услышать все в комнате.', 'The speaker reads the message on request. Everyone in the room may hear it.') }}</p>
          </form>

          <p v-if="d.notice" :role="d.failed ? 'alert' : 'status'" class="notice">{{ d.notice }}</p>

          <section v-for="group in groups" :key="group.name" class="group">
            <h2>{{ group.name }} <span v-if="group.items.length" class="num">{{ group.items.length }}</span></h2>
            <p v-if="!group.items.length" class="empty">{{ group.empty }}</p>
            <ul v-else class="card queue">
              <li v-for="item in group.items" :key="item.id">
                <div class="line">
                  <strong :class="{ search: item.kind === 'search' }">{{ item.kind === 'search' ? 'ChatGPT' : tr('Сообщение', 'Message') }}</strong>
                  <WlTag size="sm" :color="item.state === 'failed' ? 'red' : active(item) ? 'amber' : unread(item) ? 'green' : 'gray'">
                    {{ states[item.state] || (item.read ? tr('Прочитано', 'Read') : tr('Новое', 'New')) }}
                  </WlTag>
                  <time>{{ when.format(item.created * 1000) }}</time>
                </div>
                <p class="copy">{{ item.text }}</p>
                <p v-if="item.result" class="copy result">{{ item.result }}</p>
                <p v-if="item.state === 'failed'" class="danger">{{ tr('Поиск не завершился. Можно задать вопрос заново.', 'Search did not finish. Ask again.') }}</p>
                <div v-if="d.snapshot.available" class="actions" @keydown.esc="pending && confirmDelete(null)">
                  <template v-if="pending === item.id">
                    <span class="help">{{ tr('Удалить запись без возможности восстановления?', 'Delete the entry without recovery?') }}</span>
                    <WlButton id="keep" size="sm" @click="confirmDelete(null)">{{ tr('Оставить', 'Keep') }}</WlButton>
                    <WlButton id="delete-confirm" size="sm" tone="danger" variant="primary" :disabled="d.busy" @click="remove(d, item)">{{ tr('Удалить', 'Delete') }}</WlButton>
                  </template>
                  <template v-else>
                    <WlButton v-if="unread(item)" size="sm" :disabled="d.busy" @click="mutate(d, {action:'ack',id:item.id})">{{ tr('Прочитано', 'Read') }}</WlButton>
                    <WlButton v-if="active(item)" size="sm" :disabled="d.busy" @click="mutate(d, {action:'cancel',id:item.id})">{{ tr('Отменить', 'Cancel') }}</WlButton>
                    <WlButton v-else :id="'delete-' + item.id" size="sm" variant="ghost" tone="danger" :disabled="d.busy" @click="confirmDelete(item)">{{ tr('Удалить', 'Delete') }}</WlButton>
                  </template>
                </div>
              </li>
            </ul>
          </section>

          <p v-if="lang === 'en'" class="help voice">Say «{{ wakeWord }}, что нового?» (what is new?) or «Прочитай уведомления» (read the notifications). To clear an entry, say «Отметь как прочитанное» (mark as read).</p>
          <p v-else class="help voice">Скажите «{{ wakeWord }}, что нового?» или «Прочитай уведомления». Чтобы убрать запись из входящих, скажите «Отметь как прочитанное».</p>
        </template>

        <div v-else class="card placeholder placeholder-offline">
          <img class="placeholder-img" :class="{ 'img-muted': !d.snapshot?.online }" :src="activeModel.asset" width="120" height="120" alt="">
          <p>{{ d.snapshot ? tr('Колонка не отвечает. Команды недоступны.', 'Speaker is not responding. Commands are unavailable.') : tr('Подключаюсь к колонке…', 'Connecting to the speaker…') }}</p>
        </div>
      </template>

      <template v-else-if="topTab === 'air' && mode === 'reminders'">
        <Operations
          :key="[d.id, 'reminders', values[d.id]?.revision].join('/')"
          :station="d.id"
          :label="d.label"
          section="reminders"
          :profile="values[d.id]?.profile"
          :snapshot="d.snapshot"
          @changed="refresh"
        />
      </template>

      <template v-else-if="topTab === 'air' && mode === 'pager'">
        <Operations
          :key="[d.id, 'pager', values[d.id]?.revision].join('/')"
          :station="d.id"
          :label="d.label"
          section="pager"
          :profile="values[d.id]?.profile"
          :snapshot="d.snapshot"
          @changed="refresh"
        />
      </template>

      <template v-else-if="topTab === 'speaker' && mode === 'signals'">
        <div class="studio-layout">
          <div class="card studio-box">
            <img class="studio-img" :class="studioLightClass" :src="activeModel.asset" :alt="activeModel.name[lang]" width="220" height="220">
            <p class="ring-pill" :class="{ lit: d.snapshot?.light === 'on', busy: d.snapshot?.light === 'other' }">{{ light[d.snapshot?.light] || light.unknown }}</p>
            <p class="caps">{{ activeModel.caps[lang] }}</p>
            <div v-if="activeModel.hasClock" class="lcd-box">
              <SevenSegment :value="clockPreviewText" tone="amber" :dim="!d.snapshot?.online" />
            </div>
            <details class="demo-picker">
              <summary>{{ tr('Другая модель для предпросмотра', 'Preview another model') }}</summary>
              <label class="help" for="demo-model">{{ tr('Модель колонки', 'Speaker model') }}</label>
              <select id="demo-model" class="demo-select" :value="activeModel.id" @change="onModelOverride">
                <option v-for="id in MODEL_IDS" :key="id" :value="id">{{ getModel(id).name[lang] }}</option>
              </select>
            </details>
          </div>
          <div class="studio-side">
            <Signals :station="d.id" :label="d.label" :snapshot="d.snapshot" @changed="refresh" />
            <Operations
              v-if="d.snapshot?.online"
              :key="[d.id, 'control', values[d.id]?.revision].join('/')"
              :station="d.id"
              :label="d.label"
              section="control"
              :profile="values[d.id]?.profile"
              :snapshot="d.snapshot"
              @changed="refresh"
            />
          </div>
        </div>
      </template>

      <template v-else-if="topTab === 'speaker' && mode === 'preferences'">
        <Preferences :station="d.id" :label="d.label" :snapshot="d.snapshot" />
      </template>

      <template v-else-if="topTab === 'speaker' && mode === 'profile'">
        <div class="card profile-box">
          <h2>{{ tr('Профиль колонки', 'Speaker profile') }}</h2>
          <p class="help">{{ tr('Профиль меняет доступ к радио, новостям и напоминаниям в Station Companion. Настройки Яндекса и ответы ChatGPT он не ограничивает.', 'The profile changes radio, news and reminders access in Station Companion. It does not limit Yandex settings or ChatGPT answers.') }}</p>
          <div class="profile-cards" role="radiogroup" :aria-label="tr('Профиль колонки', 'Speaker profile')">
            <label
              v-for="opt in profileOptions"
              :key="opt.value"
              class="profile-card"
              :class="{ 'profile-card-on': chosenProfile === opt.value }"
            >
              <input
                type="radio"
                name="station-profile"
                :value="opt.value"
                :checked="chosenProfile === opt.value"
                :disabled="saving || !values[d.id]"
                @change="choose(d.id, opt.value)"
              >
              <span class="profile-card-copy">
                <strong class="profile-card-name">{{ opt.label }}</strong>
                <small class="help">{{ opt.value === 'adult' ? tr('Без возрастных ограничений на источники.', 'No age limits on sources.') : tr('Источники 18+ не читаются.', '18+ sources are not read.') }}</small>
              </span>
            </label>
          </div>
          <p v-if="!values[d.id]" class="help">{{ tr('Профиль недоступен', 'Profile unavailable') }}</p>
        </div>

        <div v-if="change?.station === d.id && values[d.id]" class="card confirm-profile">
          <strong>{{ d.label }} · {{ labels[change.expected] }} → {{ labels[change.profile] }}</strong>
          <p>{{ tr('Профиль меняет доступ к радио, новостям и напоминаниям в Station Companion. Настройки Яндекса и ответы ChatGPT он не ограничивает.', 'The profile changes radio, news and reminders access in Station Companion. It does not limit Yandex settings or ChatGPT answers.') }}</p>
          <div class="actions">
            <WlButton id="save-profile" variant="primary" :disabled="saving" @click="save(d.id)">{{ tr('Применить', 'Apply') }}</WlButton>
            <WlButton id="cancel-profile" :disabled="saving" @click="change = null">{{ tr('Отмена', 'Cancel') }}</WlButton>
          </div>
        </div>
        <p v-else-if="feedback?.station === d.id" :role="feedback.error ? 'alert' : 'status'" class="profile-notice">{{ feedback.message }}</p>
      </template>

      <template v-else-if="topTab === 'journals' && mode === 'logs'">
        <Journal :station="d.id" />
      </template>

      <template v-else-if="topTab === 'journals' && mode === 'insights'">
        <Insights :station="d.id" />
      </template>

      <template v-else-if="topTab === 'system' && mode === 'services'">
        <Storage v-if="d.snapshot?.online" :snapshot="d.snapshot" />
        <Operations
          :key="[d.id, 'services', values[d.id]?.revision].join('/')"
          :station="d.id"
          :label="d.label"
          section="services"
          :profile="values[d.id]?.profile"
          :snapshot="d.snapshot"
          @changed="refresh"
        />
      </template>

      <template v-else-if="topTab === 'system' && mode === 'feeds'">
        <Operations
          :key="[d.id, 'feeds', values[d.id]?.revision].join('/')"
          :station="d.id"
          :label="d.label"
          section="feeds"
          :profile="values[d.id]?.profile"
          :snapshot="d.snapshot"
          @changed="refresh"
        />
      </template>

      <template v-else-if="topTab === 'system' && mode === 'models'">
        <ModelsCatalog :active-model="activeModel.id" :selected-station-label="d.label" :can-preview="true" @preview="previewModel" />
      </template>

      <div v-if="change?.station === d.id && values[d.id] && !(topTab === 'speaker' && mode === 'profile')" class="card confirm-profile confirm-profile-late">
        <strong>{{ d.label }} · {{ labels[change.expected] }} → {{ labels[change.profile] }}</strong>
        <p>{{ tr('Профиль меняет доступ к радио, новостям и напоминаниям в Station Companion. Настройки Яндекса и ответы ChatGPT он не ограничивает.', 'The profile changes radio, news and reminders access in Station Companion. It does not limit Yandex settings or ChatGPT answers.') }}</p>
        <div class="actions">
          <WlButton id="save-profile" variant="primary" :disabled="saving" @click="save(d.id)">{{ tr('Применить', 'Apply') }}</WlButton>
          <WlButton id="cancel-profile" :disabled="saving" @click="change = null">{{ tr('Отмена', 'Cancel') }}</WlButton>
        </div>
      </div>
    </section>

    <p v-if="!d && !error" role="status">{{ tr('Загружаю список колонок…', 'Loading the speaker list…') }}</p>
  </main>
</template>
