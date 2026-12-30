<script setup>
import { computed, onMounted, onUnmounted, ref, useId, watch } from 'vue'
import { WlButton } from 'legato-ui'
import { post } from './api.js'

const props = defineProps({
  station: {
    type: String,
    required: true
  },
  label: {
    type: String,
    default: ''
  },
  snapshot: {
    type: Object,
    default: null
  }
})

const uid = useId()
const id = name => `${uid}-${name}`

const ROUTING_OPTIONS = Object.freeze([
  { value: 'auto', label: 'Автоматически' },
  { value: 'llm', label: 'Сначала ChatGPT' },
  { value: 'yandex', label: 'Сначала Яндекс' }
])

const DETAIL_OPTIONS = Object.freeze([
  { value: 'short', label: 'Кратко' },
  { value: 'normal', label: 'Обычно' },
  { value: 'full', label: 'Подробно' }
])

const LISTEN_OPTIONS = Object.freeze([
  { value: 'true', label: 'Ждать следующий вопрос' },
  { value: 'false', label: 'Не ждать следующий вопрос' }
])

const OUTPUT_LABELS = Object.freeze({
  '': 'Наушники не настроены',
  speaker: 'Динамик',
  bluetooth: 'Bluetooth-наушники'
})

const ROUTING_LABELS = Object.fromEntries(ROUTING_OPTIONS.map(o => [o.value, o.label]))
const DETAIL_LABELS = Object.fromEntries(DETAIL_OPTIONS.map(o => [o.value, o.label]))
const LISTEN_LABELS = Object.fromEntries(LISTEN_OPTIONS.map(o => [o.value, o.label]))

function parseVersion(value) {
  if (typeof value !== 'string') return null
  const match = value.trim().match(/^v?(\d+)\.(\d+)\.(\d+)(?:-[A-Za-z0-9._-]+)?$/)
  if (!match) return null
  const parts = [Number(match[1]), Number(match[2]), Number(match[3])]
  return parts.every(Number.isSafeInteger) ? parts : null
}

function isOlderThan090(version) {
  const parts = parseVersion(version)
  if (!parts) return false
  const target = [0, 9, 0]
  for (let i = 0; i < 3; i += 1) {
    if (parts[i] !== target[i]) return parts[i] < target[i]
  }
  return false
}

function normalizePreferences(raw) {
  if (!raw || typeof raw !== 'object') return null
  const routing = ['auto', 'llm', 'yandex'].includes(raw.routing) ? raw.routing : ''
  const detail = ['normal', 'short', 'full'].includes(raw.detail) ? raw.detail : ''
  const listen = raw.listen === 'true' || raw.listen === true
    ? 'true'
    : raw.listen === 'false' || raw.listen === false
      ? 'false'
      : ''
  const revision = typeof raw.revision === 'string' && raw.revision.trim() ? raw.revision.trim() : ''
  if (!routing || !detail || !listen || !revision) return null
  return { routing, detail, listen, revision }
}

function normalizeAudio(raw) {
  if (!raw || typeof raw !== 'object') return null
  const volume = typeof raw.volume === 'number' && Number.isFinite(raw.volume) && raw.volume >= 0 && raw.volume <= 100
    ? raw.volume
    : null
  const output = raw.output === '' || raw.output === 'bluetooth' || raw.output === 'speaker'
    ? raw.output
    : null
  if (output === null) return null
  return { volume, output }
}

function parseStrictVolume(raw) {
  const text = String(raw ?? '').trim()
  if (!/^\d+$/.test(text)) return null
  const value = Number(text)
  if (!Number.isSafeInteger(value) || value < 0 || value > 100) return null
  return value
}

const stationTitle = computed(() => props.label || props.station)
const online = computed(() => Boolean(props.snapshot?.online))
const bridgeVersion = computed(() => (typeof props.snapshot?.version === 'string' ? props.snapshot.version.trim() : ''))
const bridgeParsed = computed(() => parseVersion(bridgeVersion.value))
const bridgeTooOld = computed(() => online.value && isOlderThan090(bridgeVersion.value))
const bridgeUnknown = computed(() => online.value && !bridgeParsed.value)
const canUse = computed(() => online.value && !bridgeTooOld.value)

const prefsState = ref(null)
const routingDraft = ref('auto')
const detailDraft = ref('normal')
const listenDraft = ref('false')
const prefsLoading = ref(false)
const prefsBusy = ref(false)
const prefsError = ref('')
const prefsNotice = ref('')

const audioState = ref(null)
const volumeDraft = ref('')
const outputDraft = ref('speaker')
const audioLoading = ref(false)
const audioBusy = ref(false)
const audioError = ref('')
const audioNotice = ref('')

const pending = ref(null)

let disposed = false
let prefsToken = 0
let audioToken = 0

const anyBusy = computed(() => prefsBusy.value || audioBusy.value)
const hasPending = computed(() => Boolean(pending.value))

const prefsDisabled = computed(() =>
  !canUse.value || prefsLoading.value || anyBusy.value || !prefsState.value || hasPending.value
)
const audioVolumeDisabled = computed(() =>
  !canUse.value || audioLoading.value || anyBusy.value || audioState.value?.volume == null || hasPending.value
)
const audioOutputSupported = computed(() =>
  Boolean(audioState.value && audioState.value.output !== '')
)
const audioOutputDisabled = computed(() =>
  !canUse.value || audioLoading.value || anyBusy.value || !audioOutputSupported.value || hasPending.value
)

const prefsDirty = computed(() => {
  if (!prefsState.value) return false
  return (
    routingDraft.value !== prefsState.value.routing ||
    detailDraft.value !== prefsState.value.detail ||
    listenDraft.value !== prefsState.value.listen
  )
})

const outputDirty = computed(() => {
  if (!audioOutputSupported.value) return false
  return outputDraft.value !== audioState.value.output
})

const parsedVolumeDraft = computed(() => parseStrictVolume(volumeDraft.value))
const volumeDirty = computed(() => {
  if (!audioState.value || parsedVolumeDraft.value === null) return false
  if (audioState.value.volume === null) return true
  return parsedVolumeDraft.value !== audioState.value.volume
})

const currentVolumeLabel = computed(() =>
  audioState.value && audioState.value.volume !== null
    ? `${audioState.value.volume}%`
    : 'Нет данных'
)

const currentOutputLabel = computed(() => {
  if (!audioState.value) return 'Нет данных'
  return OUTPUT_LABELS[audioState.value.output] || 'Нет данных'
})

function applyPreferences(next) {
  prefsState.value = next
  routingDraft.value = next.routing
  detailDraft.value = next.detail
  listenDraft.value = next.listen
}

function applyAudio(next) {
  audioState.value = next
  volumeDraft.value = next.volume === null ? '' : String(next.volume)
  outputDraft.value = next.output === 'bluetooth' ? 'bluetooth' : 'speaker'
}

function resetState() {
  prefsToken += 1
  audioToken += 1
  prefsState.value = null
  audioState.value = null
  pending.value = null
  prefsLoading.value = false
  audioLoading.value = false
  prefsBusy.value = false
  audioBusy.value = false
  prefsError.value = ''
  prefsNotice.value = ''
  audioError.value = ''
  audioNotice.value = ''
  volumeDraft.value = ''
  outputDraft.value = 'speaker'
}

async function loadPreferences() {
  if (prefsBusy.value || hasPending.value) return
  if (!canUse.value) {
    prefsToken += 1
    prefsLoading.value = false
    prefsState.value = null
    return
  }
  const stationAtSend = props.station
  const token = ++prefsToken
  prefsLoading.value = true
  prefsError.value = ''
  try {
    const raw = await post('/api', { action: 'preferences', station: stationAtSend })
    if (disposed || token !== prefsToken || stationAtSend !== props.station) return
    const next = normalizePreferences(raw)
    if (!next) {
      throw Error('Некорректный ответ с настройками голоса.')
    }
    applyPreferences(next)
  } catch (e) {
    if (disposed || token !== prefsToken || stationAtSend !== props.station) return
    prefsState.value = null
    prefsError.value = e?.message || 'Не удалось загрузить настройки голоса.'
  } finally {
    if (!disposed && token === prefsToken) {
      prefsLoading.value = false
    }
  }
}

async function loadAudio() {
  if (audioBusy.value || hasPending.value) return
  if (!canUse.value) {
    audioToken += 1
    audioLoading.value = false
    audioState.value = null
    return
  }
  const stationAtSend = props.station
  const token = ++audioToken
  audioLoading.value = true
  audioError.value = ''
  try {
    const raw = await post('/api', { action: 'audio_status', station: stationAtSend })
    if (disposed || token !== audioToken || stationAtSend !== props.station) return
    const next = normalizeAudio(raw)
    if (!next) {
      throw Error('Некорректный ответ о состоянии звука.')
    }
    applyAudio(next)
  } catch (e) {
    if (disposed || token !== audioToken || stationAtSend !== props.station) return
    audioState.value = null
    volumeDraft.value = ''
    audioError.value = e?.message || 'Не удалось загрузить состояние звука.'
  } finally {
    if (!disposed && token === audioToken) {
      audioLoading.value = false
    }
  }
}

function refreshAll() {
  if (anyBusy.value || hasPending.value) return
  prefsNotice.value = ''
  audioNotice.value = ''
  loadPreferences()
  loadAudio()
}

function onPrefsEdit() {
  prefsNotice.value = ''
  prefsError.value = ''
}

function onAudioEdit() {
  audioNotice.value = ''
  audioError.value = ''
}

function preparePreferences() {
  prefsNotice.value = ''
  prefsError.value = ''
  if (prefsDisabled.value || !prefsState.value) return
  if (!prefsDirty.value) {
    prefsNotice.value = 'Изменений нет.'
    return
  }

  const payload = {
    action: 'set_preferences',
    station: String(props.station),
    routing: String(routingDraft.value),
    detail: String(detailDraft.value),
    listen: String(listenDraft.value),
    revision: String(prefsState.value.revision)
  }

  pending.value = {
    kind: 'preferences',
    station: props.station,
    title: 'Сохранить настройки голоса и маршрута',
    payload,
    details: [
      `Маршрут · ${ROUTING_LABELS[payload.routing] || payload.routing}`,
      `Подробность ответов ChatGPT · ${DETAIL_LABELS[payload.detail] || payload.detail}`,
      `После ответа моста · ${LISTEN_LABELS[payload.listen] || payload.listen}`
    ]
  }
}

function prepareVolume() {
  audioNotice.value = ''
  audioError.value = ''
  if (audioVolumeDisabled.value || !audioState.value) return
  const value = parseStrictVolume(volumeDraft.value)
  if (value === null) {
    audioError.value = 'Укажите целую громкость Master от 0 до 100.'
    return
  }
  if (audioState.value.volume !== null && value === audioState.value.volume) {
    audioNotice.value = 'Громкость не изменилась.'
    return
  }

  const volumeString = String(value)
  pending.value = {
    kind: 'volume',
    station: props.station,
    title: 'Изменить громкость Master',
    payload: {
      action: 'set_volume',
      station: String(props.station),
      volume: volumeString
    },
    details: [
      `Сейчас · ${currentVolumeLabel.value}`,
      `После изменения · Master ${volumeString}%`
    ]
  }
}

function prepareOutput() {
  audioNotice.value = ''
  audioError.value = ''
  if (audioOutputDisabled.value || !audioState.value) return
  if (outputDraft.value !== 'speaker' && outputDraft.value !== 'bluetooth') {
    audioError.value = 'Выберите допустимый выход звука.'
    return
  }
  if (outputDraft.value === audioState.value.output) {
    audioNotice.value = 'Выход звука не изменился.'
    return
  }

  pending.value = {
    kind: 'output',
    station: props.station,
    title: 'Переключить выход звука',
    payload: {
      action: 'set_output',
      station: String(props.station),
      output: String(outputDraft.value)
    },
    details: [
      `Сейчас · ${currentOutputLabel.value}`,
      `После изменения · ${OUTPUT_LABELS[outputDraft.value]}`
    ]
  }
}

function cancelPending() {
  if (anyBusy.value) return
  pending.value = null
}

async function confirmPending() {
  if (!pending.value || anyBusy.value) return
  const currentPending = pending.value
  if (currentPending.station !== props.station || !canUse.value) {
    pending.value = null
    if (currentPending.kind === 'preferences') {
      prefsError.value = 'Колонка изменилась или недоступна. Повторите загрузку.'
    } else {
      audioError.value = 'Колонка изменилась или недоступна. Повторите загрузку.'
    }
    return
  }

  const stationAtSend = currentPending.station
  const { kind, payload } = currentPending
  pending.value = null

  if (kind === 'preferences') {
    if (!prefsState.value || prefsState.value.revision !== payload.revision) {
      prefsError.value = 'Настройки устарели. Обновите данные и повторите выбор.'
      return
    }
    const token = ++prefsToken
    prefsBusy.value = true
    prefsError.value = ''
    prefsNotice.value = ''
    try {
      const raw = await post('/api', payload)
      if (disposed || token !== prefsToken || stationAtSend !== props.station) return
      const next = normalizePreferences(raw)
      if (!next) throw Error('Нет подтверждения новых настроек голоса.')
      applyPreferences(next)
      prefsNotice.value = 'Настройки голоса сохранены.'
    } catch (e) {
      if (disposed || token !== prefsToken || stationAtSend !== props.station) return
      prefsError.value = e?.message || 'Не удалось сохранить настройки голоса.'
    } finally {
      if (!disposed && token === prefsToken) {
        prefsBusy.value = false
      }
    }
    return
  }

  const token = ++audioToken
  audioBusy.value = true
  audioError.value = ''
  audioNotice.value = ''
  try {
    const raw = await post('/api', payload)
    if (disposed || token !== audioToken || stationAtSend !== props.station) return
    const next = normalizeAudio(raw)
    if (!next || (kind === 'output' && next.output !== payload.output) ||
        (kind === 'volume' && next.volume === null)) throw Error('Нет подтверждения состояния звука.')
    applyAudio(next)
    audioNotice.value = kind === 'volume'
      ? `Громкость Master обновлена (${currentVolumeLabel.value}).`
      : `Подключение подтверждено · ${currentOutputLabel.value}.`
  } catch (e) {
    if (disposed || token !== audioToken || stationAtSend !== props.station) return
    audioError.value = e?.message || (kind === 'volume' ? 'Не удалось изменить громкость.' : 'Не удалось переключить выход звука.')
  } finally {
    if (!disposed && token === audioToken) {
      audioBusy.value = false
    }
  }
}

watch(() => props.station, () => {
  resetState()
  if (canUse.value) refreshAll()
})

watch(canUse, (allowed, prevAllowed) => {
  if (!allowed) resetState()
  else if (!prevAllowed) refreshAll()
})

onMounted(() => {
  if (canUse.value) refreshAll()
})

onUnmounted(() => {
  disposed = true
  prefsToken += 1
  audioToken += 1
})
</script>

<template>
  <section class="prefs" :aria-labelledby="id('title')">
    <header class="prefs-header">
      <h2 :id="id('title')">Голос и звук</h2>
      <div class="prefs-meta">
        <span>{{ stationTitle }}</span>
        <WlButton
          size="sm"
          :disabled="!canUse || prefsLoading || audioLoading || anyBusy || hasPending"
          @click="refreshAll"
        >
          Обновить
        </WlButton>
      </div>
    </header>

    <p v-if="!online" class="prefs-warning" role="status">
      Колонка не в сети. Настройки голоса и звука недоступны.
    </p>
    <p v-else-if="bridgeTooOld" class="prefs-warning" role="status">
      Установлен мост {{ bridgeVersion }}. Для раздела «Голос и звук» требуется версия 0.9.0-station или новее.
    </p>
    <p v-else-if="bridgeUnknown" class="prefs-note" role="status">
      Версия моста не определена. Если на колонке старая версия, сервер отклонит запрос.
    </p>

    <div
      v-if="pending && pending.station === station"
      class="prefs-confirm"
      role="group"
      aria-label="Подтверждение изменения"
    >
      <strong>{{ stationTitle }} · {{ pending.title }}</strong>
      <ul class="prefs-confirm-list">
        <li v-for="line in pending.details" :key="line">{{ line }}</li>
      </ul>
      <p class="prefs-note">Пока открыто подтверждение, редактирование форм приостановлено.</p>
      <div class="prefs-actions">
        <WlButton variant="primary" size="sm" :disabled="anyBusy" @click="confirmPending">
          Подтвердить
        </WlButton>
        <WlButton size="sm" :disabled="anyBusy" @click="cancelPending">
          Отмена
        </WlButton>
      </div>
    </div>

    <div class="prefs-grid">
      <section class="prefs-card" :aria-labelledby="id('voice-title')">
        <div class="prefs-card-head">
          <h3 :id="id('voice-title')">Голос и маршрут</h3>

        </div>

        <p v-if="prefsLoading" class="prefs-note" role="status">Загружаю настройки голоса…</p>
        <p v-if="prefsError" class="prefs-error" role="alert">{{ prefsError }}</p>
        <p v-if="prefsNotice" class="prefs-status" role="status">{{ prefsNotice }}</p>

        <form class="prefs-form" novalidate @submit.prevent="preparePreferences">
          <fieldset class="prefs-fieldset" :disabled="prefsDisabled">
            <legend class="prefs-legend">Маршрут общих вопросов</legend>
            <div class="prefs-radios">
              <label v-for="opt in ROUTING_OPTIONS" :key="opt.value" class="prefs-radio">
                <input
                  v-model="routingDraft"
                  type="radio"
                  :name="id('routing')"
                  :value="opt.value"
                  @change="onPrefsEdit"
                >
                <span>{{ opt.label }}</span>
              </label>
            </div>
            <p class="prefs-note">
              Применяется только к вопросам без специальных правил. Таймеры, продолжение диалога и воспроизведение всегда имеют приоритет.
            </p>
          </fieldset>

          <fieldset class="prefs-fieldset" :disabled="prefsDisabled">
            <legend class="prefs-legend">Подробность ответов ChatGPT</legend>
            <div class="prefs-radios">
              <label v-for="opt in DETAIL_OPTIONS" :key="opt.value" class="prefs-radio">
                <input
                  v-model="detailDraft"
                  type="radio"
                  :name="id('detail')"
                  :value="opt.value"
                  @change="onPrefsEdit"
                >
                <span>{{ opt.label }}</span>
              </label>
            </div>
            <p class="prefs-note">Задает стиль и длину ответов ChatGPT.</p>
          </fieldset>

          <fieldset class="prefs-fieldset" :disabled="prefsDisabled">
            <legend class="prefs-legend">После ответа моста</legend>
            <div class="prefs-radios">
              <label v-for="opt in LISTEN_OPTIONS" :key="opt.value" class="prefs-radio">
                <input
                  v-model="listenDraft"
                  type="radio"
                  :name="id('listen')"
                  :value="opt.value"
                  @change="onPrefsEdit"
                >
                <span>{{ opt.label }}</span>
              </label>
            </div>
            <p class="prefs-note">Колонка может ждать следующего вопроса после ответа ChatGPT. На штатные ответы Яндекса настройка не влияет.</p>
          </fieldset>

          <div class="prefs-actions">
            <WlButton type="submit" size="sm" :disabled="prefsDisabled || !prefsDirty">
              Проверить и сохранить
            </WlButton>
            <WlButton
              size="sm"
              :disabled="!canUse || prefsLoading || anyBusy || hasPending"
              @click="loadPreferences"
            >
              Перечитать
            </WlButton>
          </div>
        </form>
      </section>

      <section class="prefs-card" :aria-labelledby="id('audio-title')">
        <div class="prefs-card-head">
          <h3 :id="id('audio-title')">Звук</h3>
          <span class="prefs-note">Микшер Master</span>
        </div>

        <p v-if="audioLoading" class="prefs-note" role="status">Загружаю состояние звука…</p>
        <p v-if="audioError" class="prefs-error" role="alert">{{ audioError }}</p>
        <p v-if="audioNotice" class="prefs-status" role="status">{{ audioNotice }}</p>

        <form class="prefs-form" novalidate @submit.prevent="prepareVolume">
          <div class="prefs-readout">
            <span>Текущая громкость Master</span>
            <strong>{{ currentVolumeLabel }}</strong>
          </div>
          <div class="prefs-field">
            <label :for="id('volume')">Новая громкость Master, % (от 0 до 100)</label>
            <div class="prefs-input-row">
              <input
                :id="id('volume')"
                v-model="volumeDraft"
                class="prefs-input"
                type="number"
                min="0"
                max="100"
                step="1"
                placeholder="от 0 до 100"
                :disabled="audioVolumeDisabled"
                @input="onAudioEdit"
              >
              <WlButton type="submit" size="sm" :disabled="audioVolumeDisabled || !volumeDirty">
                Применить
              </WlButton>
            </div>
          </div>
          <p class="prefs-note">Уровень микшера в процентах. У Алисы своя шкала громкости.</p>
        </form>

        <form class="prefs-form prefs-section" novalidate @submit.prevent="prepareOutput">
          <div class="prefs-readout">
            <span>По состоянию Bluetooth</span>
            <strong>{{ currentOutputLabel }}</strong>
          </div>
          <div class="prefs-field">
            <label :for="id('output')">Выход звука</label>
            <select
              :id="id('output')"
              v-model="outputDraft"
              class="prefs-select"
              :disabled="audioOutputDisabled"
              @change="onAudioEdit"
            >
              <option value="speaker">Динамик</option>
              <option value="bluetooth">Bluetooth-наушники</option>
            </select>
          </div>
          <p v-if="audioState && audioState.output === ''" class="prefs-note">
            Колонка не видит настроенных наушников. Переключение недоступно.
          </p>
          <div class="prefs-actions">
            <WlButton type="submit" size="sm" :disabled="audioOutputDisabled || !outputDirty">
              Переключить выход
            </WlButton>
            <WlButton
              size="sm"
              :disabled="!canUse || audioLoading || anyBusy || hasPending"
              @click="loadAudio"
            >
              Перечитать
            </WlButton>
          </div>
        </form>
      </section>
    </div>
  </section>
</template>
