<script setup>
import { computed } from 'vue'
import { WlTag } from 'legato-ui'

const props = defineProps({
  snapshot: {
    type: Object,
    default: null
  }
})

const UNITS = ['Б', 'КиБ', 'МиБ', 'ГиБ', 'ТиБ']

function isFiniteNonNegative(value) {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0
}

function formatBytes(bytes) {
  if (!isFiniteNonNegative(bytes)) return 'Нет данных'
  let value = bytes
  let unit = 0
  while (value >= 1024 && unit < UNITS.length - 1) {
    value /= 1024
    unit += 1
  }
  const formatter = new Intl.NumberFormat('ru-RU', {
    maximumFractionDigits: unit === 0 ? 0 : value >= 100 ? 0 : 1
  })
  return `${formatter.format(value).replace(/\u202f/g, '\u00a0')} ${UNITS[unit]}`
}

function parseVersion(value) {
  if (typeof value !== 'string') return null
  const match = value.trim().match(/^v?(\d+)\.(\d+)\.(\d+)(?:-[A-Za-z0-9._-]+)?$/)
  if (!match) return null
  const parts = [Number(match[1]), Number(match[2]), Number(match[3])]
  return parts.every(Number.isSafeInteger) ? parts : null
}

function compareVersions(installed, target) {
  const a = parseVersion(installed)
  const b = parseVersion(target)
  if (!a || !b) return null
  for (let i = 0; i < 3; i += 1) {
    if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1
  }
  return 0
}

function cleanText(value) {
  return typeof value === 'string' && value.trim() ? value.trim() : ''
}

function normalizeVolume(raw) {
  const total = isFiniteNonNegative(raw?.total_bytes) && raw.total_bytes > 0 ? raw.total_bytes : null
  const available = isFiniteNonNegative(raw?.available_bytes) ? raw.available_bytes : null
  const consistent = total !== null && available !== null && available <= total
  const used = consistent ? total - available : null
  const usedPercent = consistent ? Math.round((used / total) * 100) : null
  const readOnly = typeof raw?.read_only === 'boolean' ? raw.read_only : null
  return { total, available, used, usedPercent, consistent, readOnly }
}

function readOnlyLabel(flag) {
  if (flag === true) return 'Только чтение'
  if (flag === false) return 'Доступна запись'
  return 'Режим записи неизвестен'
}

function readOnlyColor(flag) {
  if (flag === true) return 'amber'
  if (flag === false) return 'green'
  return 'gray'
}

const modelName = computed(() => ({cucumber:'Миди',plum:'Лайт 2'})[props.snapshot?.model])

const releaseCatalog = computed(() => {
  const src = props.snapshot?.releases
  return src && typeof src === 'object' ? src : {}
})

const components = computed(() => {
  const snap = props.snapshot || {}
  const catalog = releaseCatalog.value
  return [
    { key: 'bridge', label: 'Мост', installed: snap.version, latest: catalog.bridge },
    { key: 'hardware', label: 'Устройство', installed: snap.hardware, latest: catalog.hardware }
  ].map(item => {
    const installedText = cleanText(item.installed)
    const latestText = cleanText(item.latest)
    const cmp = compareVersions(installedText, latestText)
    if (cmp === -1) {
      return { ...item, installedText, latestText, state: 'update', status: 'Доступно обновление', color: 'amber' }
    }
    if (cmp === 0) {
      return { ...item, installedText, latestText, state: 'current', status: 'Актуальна', color: 'green' }
    }
    if (cmp === 1) {
      return { ...item, installedText, latestText, state: 'newer', status: 'Новее каталога', color: 'blue' }
    }
    return {
      ...item,
      installedText,
      latestText,
      state: 'unknown',
      status: installedText && latestText ? 'Не удалось сравнить' : 'Нет данных',
      color: 'gray'
    }
  })
})

const updateSummary = computed(() => {
  const count = components.value.filter(item => item.state === 'update').length
  if (count === 1) return 'В каталоге есть одна более новая версия.'
  if (count > 1) return `В каталоге есть обновления для ${count} компонентов.`
  if (components.value.some(item => item.state === 'unknown')) return 'Не все версии удалось сравнить.'
  return 'Обновлений нет. Установленные версии не старше каталога.'
})

const storage = computed(() => {
  const raw = props.snapshot?.storage
  const sameFs = typeof raw?.same_filesystem === 'boolean' ? raw.same_filesystem : null
  const executable = normalizeVolume(raw?.executable)
  const staging = normalizeVolume(raw?.staging)
  return { present: Boolean(raw && typeof raw === 'object'), sameFs, executable, staging }
})

const volumes = computed(() => {
  const { sameFs, executable, staging } = storage.value
  if (sameFs === true) {
    const primary = executable.consistent
      ? executable
      : staging.consistent
        ? staging
        : executable.total !== null || executable.available !== null
          ? executable
          : staging
    const differs =
      executable.consistent &&
      staging.consistent &&
      (executable.total !== staging.total || executable.available !== staging.available)
    return [
      {
        key: 'shared',
        title: 'Общая файловая система',
        meterLabel: 'Занято на общей файловой системе',
        note: differs
          ? 'Указана общая файловая система, объемы не суммируются. Показан раздел программ.'
          : 'Программы и каталог обновлений находятся на одной файловой системе. Объемы не суммируются.',
        volume: primary,
        modes: [
          { key: 'executable', label: 'Программы', readOnly: executable.readOnly },
          { key: 'staging', label: 'Подготовка', readOnly: staging.readOnly }
        ]
      }
    ]
  }

  return [
    {
      key: 'executable',
      title: 'Раздел программ',
      meterLabel: 'Занято на разделе программ',
      note: '',
      volume: executable,
      modes: [{ key: 'executable', label: 'Программы', readOnly: executable.readOnly }]
    },
    {
      key: 'staging',
      title: 'Каталог подготовки обновлений',
      meterLabel: 'Занято в каталоге подготовки обновлений',
      note: '',
      volume: staging,
      modes: [{ key: 'staging', label: 'Подготовка', readOnly: staging.readOnly }]
    }
  ]
})

const filesystemNote = computed(() => {
  if (!storage.value.present) return 'Нет данных о файловых системах.'
  if (storage.value.sameFs === true) return ''
  if (storage.value.sameFs === false) return 'Программы и каталог обновлений на разных файловых системах.'
  return 'Совпадение файловых систем неизвестно. Объемы не суммируются.'
})
</script>

<template>
  <section class="card storage" aria-labelledby="storage-title">
    <header class="heading">
      <h2 id="storage-title">Память и версии</h2>
      <WlTag size="sm" color="gray">
        {{ modelName ? `Модель ${modelName}` : 'Модель неизвестна' }}
      </WlTag>
    </header>

    <p v-if="!snapshot" class="help">Нет данных от колонки.</p>

    <template v-else>
      <section class="storage-updates" aria-labelledby="storage-updates-title">
        <h3 id="storage-updates-title">Версии и обновления</h3>
        <p class="help">{{ updateSummary }}</p>
        <ul class="queue storage-list">
          <li v-for="item in components" :key="item.key">
            <div class="line">
              <strong>{{ item.label }}</strong>
              <WlTag size="sm" :color="item.color">{{ item.status }}</WlTag>
            </div>
            <dl class="timing">
              <div>
                <dt>Установлена</dt>
                <dd>
                  <code v-if="item.installedText">{{ item.installedText }}</code>
                  <span v-else class="help">Нет данных</span>
                </dd>
              </div>
              <div>
                <dt>В каталоге</dt>
                <dd>
                  <code v-if="item.latestText">{{ item.latestText }}</code>
                  <span v-else class="help">Нет данных</span>
                </dd>
              </div>
            </dl>
          </li>
        </ul>
        <p class="help">Каталог справочный. Установка обновлений из панели недоступна.</p>
      </section>

      <section class="storage-volumes" aria-labelledby="storage-volumes-title">
        <h3 id="storage-volumes-title">Свободное место</h3>
        <p v-if="filesystemNote" class="help">{{ filesystemNote }}</p>

        <section
          v-for="entry in volumes"
          :key="entry.key"
          class="storage-volume"
          :aria-labelledby="`storage-volume-${entry.key}`"
        >
          <div class="line">
            <strong :id="`storage-volume-${entry.key}`">{{ entry.title }}</strong>
            <WlTag
              v-for="mode in entry.modes"
              :key="mode.key"
              size="sm"
              :color="readOnlyColor(mode.readOnly)"
            >
              {{ entry.modes.length > 1 ? `${mode.label}: ${readOnlyLabel(mode.readOnly)}` : readOnlyLabel(mode.readOnly) }}
            </WlTag>
          </div>
          <p v-if="entry.note" class="help">{{ entry.note }}</p>

          <div v-if="entry.volume.consistent" class="storage-meter">
            <meter
              :min="0"
              :max="entry.volume.total"
              :value="entry.volume.used"
              :low="entry.volume.total * 0.7"
              :high="entry.volume.total * 0.9"
              :optimum="0"
              :aria-label="entry.meterLabel"
            >
              {{ entry.volume.usedPercent }}%
            </meter>
            <span class="help">{{ entry.volume.usedPercent }}% занято</span>
          </div>
          <p v-else class="help">
            {{ entry.volume.total !== null && entry.volume.available !== null ? 'Несогласованные данные об объеме.' : 'Недостаточно данных для шкалы заполнения.' }}
          </p>

          <dl class="timing">
            <div>
              <dt>Свободно</dt>
              <dd>{{ formatBytes(entry.volume.available) }}</dd>
            </div>
            <div>
              <dt>Занято</dt>
              <dd>{{ formatBytes(entry.volume.used) }}</dd>
            </div>
            <div>
              <dt>Всего</dt>
              <dd>{{ formatBytes(entry.volume.total) }}</dd>
            </div>
          </dl>
        </section>
      </section>
    </template>
  </section>
</template>
