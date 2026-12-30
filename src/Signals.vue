<script setup>
import { computed, onUnmounted, ref, useId, watch } from 'vue'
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

const emit = defineEmits(['changed'])

const uid = useId()
const id = name => `${uid}-${name}`

const SUNRISE_COLOR = 'ff9628'
const SUNRISE_BRIGHTNESS = '100'
const PRESETS = Object.freeze([
  { key: 'amber', hex: 'ff8800', label: 'Янтарный', dotClass: 'signals-dot-amber' },
  { key: 'warm', hex: 'ffcf70', label: 'Теплый', dotClass: 'signals-dot-warm' },
  { key: 'coral', hex: 'ff5566', label: 'Коралловый', dotClass: 'signals-dot-coral' },
  { key: 'aqua', hex: '4dd8c7', label: 'Бирюзовый', dotClass: 'signals-dot-aqua' },
  { key: 'violet', hex: '8a7bff', label: 'Фиолетовый', dotClass: 'signals-dot-violet' },
  { key: 'white', hex: 'ffffff', label: 'Белый', dotClass: 'signals-dot-white' }
])
const CLOCK_MINUTES = ['1', '5', '10', '15']

const ringEffect = ref('steady')
const ringColor = ref('#ff8800')
const ringBrightness = ref('50')
const ringSeconds = ref('30')

const clockMode = ref('time')
const clockDegrees = ref('20')
const clockMinutes = ref('5')

const busy = ref(false)
const pending = ref(null)
const error = ref('')
const notice = ref('')
const pendingNotice = ref('')

let disposed = false
let activeToken = 0

const online = computed(() => Boolean(props.snapshot?.online && props.snapshot?.healthy))
const hasRing = computed(() => Boolean(props.snapshot?.features?.ring))
const hasClock = computed(() => Boolean(props.snapshot?.features?.clock))
const hasAnyFeature = computed(() => hasRing.value || hasClock.value)
const stationTitle = computed(() => props.label || props.station)
const ringDisabled = computed(() => busy.value || !online.value || !hasRing.value)
const clockDisabled = computed(() => busy.value || !online.value || !hasClock.value)

const normalizedColor = computed(() => {
  const raw = String(ringColor.value || '').trim().replace(/^#/, '').toLowerCase()
  return /^[0-9a-f]{6}$/.test(raw) ? raw : ''
})

const secondsMin = computed(() => (ringEffect.value === 'sunrise' ? 30 : 5))
const secondsMax = 300

function clearMessages() {
  error.value = ''
  notice.value = ''
  pendingNotice.value = ''
}

function clearPending(action) {
  if (!pending.value) return
  if (!action || pending.value.action === action) {
    pending.value = null
  }
}

function parseStrictInt(raw, min, max) {
  const text = String(raw ?? '').trim()
  if (!/^[+-]?\d+$/.test(text)) return null
  const value = Number(text)
  if (!Number.isSafeInteger(value) || value < min || value > max) return null
  return value === 0 ? 0 : value
}

function setRingEffect(next) {
  if (ringDisabled.value || (next !== 'steady' && next !== 'sunrise')) return
  ringEffect.value = next
  const min = next === 'sunrise' ? 30 : 5
  const current = parseStrictInt(ringSeconds.value, 1, 300)
  if (current === null || current < min) {
    ringSeconds.value = String(min)
  }
  clearPending('ring')
  error.value = ''
}

function selectPreset(hex) {
  if (ringDisabled.value || ringEffect.value !== 'steady') return
  ringColor.value = `#${hex}`
  clearPending('ring')
  error.value = ''
}

function onRingInput() {
  clearPending('ring')
  error.value = ''
}

function onClockInput() {
  clearPending('clock')
  error.value = ''
}

function prepareRing() {
  clearMessages()
  clearPending()
  if (ringDisabled.value) {
    error.value = !online.value
      ? 'Колонка не в сети. Команды недоступны.'
      : 'Управление кольцом не поддерживается этой колонкой.'
    return
  }

  const effect = ringEffect.value === 'sunrise' ? 'sunrise' : 'steady'
  const seconds = parseStrictInt(ringSeconds.value, secondsMin.value, secondsMax)
  if (seconds === null) {
    error.value = effect === 'sunrise'
      ? 'Для рассвета укажите длительность от 30 до 300 секунд.'
      : 'Для кольца укажите длительность от 5 до 300 секунд.'
    return
  }

  let color = SUNRISE_COLOR
  let brightness = SUNRISE_BRIGHTNESS
  if (effect === 'steady') {
    if (!normalizedColor.value) {
      error.value = 'Выберите корректный цвет кольца.'
      return
    }
    const parsedBrightness = parseStrictInt(ringBrightness.value, 1, 100)
    if (parsedBrightness === null) {
      error.value = 'Яркость должна быть целым числом от 1 до 100.'
      return
    }
    color = normalizedColor.value
    brightness = String(parsedBrightness)
  }

  const payload = {
    action: 'ring',
    station: String(props.station),
    color,
    brightness,
    effect,
    seconds: String(seconds)
  }

  const description = effect === 'sunrise'
    ? `Кольцо · Рассвет, фиксированный цвет #${SUNRISE_COLOR}, яркость 100%, ${seconds} с`
    : `Кольцо · Постоянный цвет #${color}, яркость ${brightness}%, ${seconds} с`

  pending.value = {
    station: props.station,
    action: 'ring',
    payload,
    description
  }
}

function prepareClock() {
  clearMessages()
  clearPending()
  if (clockDisabled.value) {
    error.value = !online.value
      ? 'Колонка не в сети. Команды недоступны.'
      : 'Управление часами не поддерживается этой колонкой.'
    return
  }

  const mode = ['time', 'weather', 'temperature'].includes(clockMode.value) ? clockMode.value : ''
  if (!mode) {
    error.value = 'Выберите режим часов.'
    return
  }

  const minutes = String(clockMinutes.value)
  if (!CLOCK_MINUTES.includes(minutes)) {
    error.value = 'Выберите срок от 1 до 15 минут.'
    return
  }

  let degrees = ''
  if (mode === 'temperature') {
    const parsedDegrees = parseStrictInt(clockDegrees.value, -60, 60)
    if (parsedDegrees === null) {
      error.value = 'Температура должна быть целым числом от -60 до 60.'
      return
    }
    degrees = String(parsedDegrees)
  }

  const payload = {
    action: 'clock',
    station: String(props.station),
    mode,
    degrees,
    minutes: mode === 'time' ? '1' : minutes
  }

  const modeText = mode === 'time'
    ? 'Обычные часы'
    : mode === 'weather'
      ? 'Погода автоматически'
      : `Температура ${degrees}°C`

  pending.value = {
    station: props.station,
    action: 'clock',
    payload,
    description: mode === 'time' ? 'Часы до следующего обновления погоды' : `Часы · ${modeText}, до ${minutes} мин`
  }
}

async function confirmSave() {
  if (!pending.value || busy.value) return
  if (pending.value.station !== props.station) {
    pending.value = null
    error.value = 'Колонка изменилась. Повторите настройку.'
    return
  }
  const { payload, action, station: stationAtSend } = pending.value
  const allowed = online.value && (action === 'ring' ? hasRing.value : hasClock.value)
  if (!allowed) {
    pending.value = null
    error.value = 'Команда сейчас недоступна для этой колонки.'
    return
  }

  busy.value = true
  pending.value = null
  clearMessages()
  const token = ++activeToken

  try {
    const result = await post('/api', payload)
    if (disposed || token !== activeToken || stationAtSend !== props.station) return
    if (result?.pending) {
      pendingNotice.value = 'Команда принята и ожидает применения на колонке.'
      if (result?.ok === true) emit('changed')
      return
    }
    if (result?.ok !== true) {
      throw Error('Нет подтверждения операции.')
    }
    notice.value = action === 'ring'
      ? 'Колонка приняла команду для кольца.'
      : 'Колонка приняла команду для часов.'
    emit('changed')
  } catch (e) {
    if (disposed || token !== activeToken || stationAtSend !== props.station) return
    error.value = e?.message || 'Не удалось сохранить настройку.'
  } finally {
    if (!disposed && token === activeToken) {
      busy.value = false
    }
  }
}

watch(online, active => { if (!active) clearPending() })
watch(() => props.station, () => {
  activeToken += 1
  busy.value = false
  pending.value = null
  clearMessages()
})

onUnmounted(() => {
  disposed = true
  activeToken += 1
})
</script>

<template>
  <section class="signals" :aria-labelledby="id('title')">
    <header class="signals-header">
      <h2 :id="id('title')">Подсветка и часы</h2>
      <span class="signals-note">{{ stationTitle }}</span>
    </header>

    <p v-if="!online" class="signals-warning" role="status">
      {{ snapshot?.online ? 'Нет подтверждения от службы устройства.' : 'Колонка не в сети.' }} Изменение подсветки и часов недоступно.
    </p>
    <p v-else-if="!hasAnyFeature" class="signals-note" role="status">
      Эта колонка не поддерживает управление кольцом и часами.
    </p>


    <div class="signals-grid">
      <section class="signals-card" :aria-labelledby="id('ring-title')">
        <div class="signals-card-head">
          <h3 :id="id('ring-title')">Кольцо</h3>
          <span class="signals-badge">{{ hasRing ? 'Поддерживается' : 'Недоступно' }}</span>
        </div>
        <p v-if="online && !hasRing" class="signals-hint">Для цвета и рассвета нужна служба station-hw с защитой кольца из версии 0.9.0.</p>

        <form class="signals-form" novalidate @submit.prevent="prepareRing">
          <fieldset class="signals-fieldset" :disabled="ringDisabled">
            <legend class="signals-legend">Эффект</legend>
            <div class="signals-radios">
              <label class="signals-radio">
                <input
                  type="radio"
                  :name="id('ring-effect')"
                  value="steady"
                  :checked="ringEffect === 'steady'"
                  @change="setRingEffect('steady')"
                >
                <span>Постоянное свечение</span>
              </label>
              <label class="signals-radio">
                <input
                  type="radio"
                  :name="id('ring-effect')"
                  value="sunrise"
                  :checked="ringEffect === 'sunrise'"
                  @change="setRingEffect('sunrise')"
                >
                <span>Рассвет</span>
              </label>
            </div>
          </fieldset>

          <template v-if="ringEffect === 'steady'">
            <div class="signals-field">
              <label :for="id('ring-color')">Цвет</label>
              <div class="signals-color-row">
                <input
                  :id="id('ring-color')"
                  v-model="ringColor"
                  class="signals-color-input"
                  type="color"
                  :disabled="ringDisabled"
                  @input="onRingInput"
                >
                <span class="signals-hex">{{ normalizedColor ? `#${normalizedColor}` : 'Неверный цвет' }}</span>
              </div>
              <div class="signals-presets" role="group" aria-label="Готовые цвета">
                <button
                  v-for="preset in PRESETS"
                  :key="preset.key"
                  type="button"
                  class="signals-swatch"
                  :aria-pressed="normalizedColor === preset.hex"
                  :disabled="ringDisabled"
                  @click="selectPreset(preset.hex)"
                >
                  <span class="signals-dot" :class="preset.dotClass" aria-hidden="true"></span>
                  <span>{{ preset.label }}</span>
                </button>
              </div>
            </div>

            <div class="signals-field">
              <div class="signals-label-row">
                <label :for="id('ring-brightness')">Яркость</label>
                <output :for="id('ring-brightness')" class="signals-value">{{ ringBrightness }}%</output>
              </div>
              <input
                :id="id('ring-brightness')"
                v-model="ringBrightness"
                class="signals-range"
                type="range"
                min="1"
                max="100"
                step="1"
                :disabled="ringDisabled"
                @input="onRingInput"
              >
            </div>
          </template>
          <p v-else class="signals-hint">
            Анимация рассвета использует фиксированный цвет #{{ SUNRISE_COLOR }} и яркость 100%. Длительность от 30 до 300 секунд.
          </p>

          <div class="signals-field">
            <label :for="id('ring-seconds')">Длительность, сек (от {{ secondsMin }} до {{ secondsMax }})</label>
            <input
              :id="id('ring-seconds')"
              v-model="ringSeconds"
              class="signals-input"
              type="number"
              inputmode="numeric"
              :min="secondsMin"
              :max="secondsMax"
              step="1"
              required
              :disabled="ringDisabled"
              @input="onRingInput"
            >
          </div>

          <div class="signals-actions">
            <WlButton type="submit" size="sm" :disabled="ringDisabled">
              Применить подсветку
            </WlButton>
          </div>
          <p class="signals-hint">Перед включением подсветки панель попросит подтверждение.</p>
        </form>
      </section>

      <section class="signals-card" :aria-labelledby="id('clock-title')">
        <div class="signals-card-head">
          <h3 :id="id('clock-title')">Часы</h3>
          <span class="signals-badge">{{ hasClock ? 'Поддерживается' : 'Недоступно' }}</span>
        </div>

        <form class="signals-form" novalidate @submit.prevent="prepareClock">
          <fieldset class="signals-fieldset" :disabled="clockDisabled">
            <legend class="signals-legend">Режим экрана</legend>
            <div class="signals-radios">
              <label class="signals-radio">
                <input
                  v-model="clockMode"
                  type="radio"
                  :name="id('clock-mode')"
                  value="time"
                  @change="onClockInput"
                >
                <span>Обычные часы</span>
              </label>
              <label class="signals-radio">
                <input
                  v-model="clockMode"
                  type="radio"
                  :name="id('clock-mode')"
                  value="weather"
                  @change="onClockInput"
                >
                <span>Температура на улице</span>
              </label>
              <label class="signals-radio">
                <input
                  v-model="clockMode"
                  type="radio"
                  :name="id('clock-mode')"
                  value="temperature"
                  @change="onClockInput"
                >
                <span>Своя температура</span>
              </label>
            </div>
          </fieldset>

          <p v-if="clockMode === 'time'" class="signals-hint">
            Штатные часы без температуры до следующей синхронизации.
          </p>
          <p v-else-if="clockMode === 'weather'" class="signals-hint">
            Колонка запросит текущую температуру у службы погоды.
          </p>
          <div v-else class="signals-field">
            <label :for="id('clock-degrees')">Температура, °C (целое число от -60 до 60)</label>
            <input
              :id="id('clock-degrees')"
              v-model="clockDegrees"
              class="signals-input"
              type="number"
              min="-60"
              max="60"
              step="1"
              required
              :disabled="clockDisabled"
              @input="onClockInput"
            >
          </div>

          <div v-if="clockMode !== 'time'" class="signals-field">
            <label :for="id('clock-minutes')">Срок показа</label>
            <select
              :id="id('clock-minutes')"
              v-model="clockMinutes"
              class="signals-select"
              :disabled="clockDisabled"
              @change="onClockInput"
            >
              <option v-for="m in CLOCK_MINUTES" :key="m" :value="m">{{ m }} мин</option>
            </select>
          </div>

          <p class="signals-hint">
            Температура появляется, когда экран свободен. Следующее обновление погоды может заменить ее раньше.
          </p>

          <div class="signals-actions">
            <WlButton type="submit" size="sm" :disabled="clockDisabled">
              Применить часы
            </WlButton>
          </div>
        </form>
      </section>
    </div>

    <div
      v-if="pending && pending.station === station"
      class="signals-confirm"
      role="group"
      aria-label="Подтверждение"
    >
      <strong>{{ stationTitle }} · {{ pending.description }}</strong>
      <div class="signals-actions">
        <WlButton
          variant="primary"
          size="sm"
          :disabled="busy || !online || (pending.action === 'ring' ? !hasRing : !hasClock)"
          @click="confirmSave"
        >
          Подтвердить
        </WlButton>
        <WlButton size="sm" :disabled="busy" @click="clearPending()">
          Отмена
        </WlButton>
      </div>
    </div>

    <p v-if="error" class="signals-error" role="alert">{{ error }}</p>
    <p v-if="pendingNotice" class="signals-pending" role="status">{{ pendingNotice }}</p>
    <p v-if="notice" class="signals-status" role="status">{{ notice }}</p>
  </section>
</template>
