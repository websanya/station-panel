<script setup>
import { ref, shallowRef, computed, watch, onUnmounted } from 'vue'
import { WlButton, WlInput, WlTag } from 'legato-ui'
import { post } from './api.js'
import { providers as routes, problem as isError } from './insights.js'
import { dialogs, needsEarlierPage } from './dialogs.js'

const props = defineProps({ station: { type: String, required: true } })
const sources = {conversation:'Реплики', bridge:'Мост', hardware:'Устройство', alice:'Алиса', media:'Плеер'}
const events = {media:'Команда плееру', media_state:'Состояние плеера', timing:'Диагностика', request:'Запрос', transcript:'Распознано', route:'Маршрут', response:'Ответ', cancel:'Прерывание', playback:'Воспроизведение', unstructured:'Служебное событие', oversized:'Слишком длинная запись'}
const playback = {no_speech:'Речь не обнаружена', canceled:'Воспроизведение отменено', unknown:'Нет подтверждения от плеера', error:'Ошибка плеера', finished:'Воспроизведение завершено', started:'Воспроизведение началось', interrupted:'Воспроизведение прервано', failed:'Ошибка воспроизведения', ended:'Воспроизведение завершено'}

const source = ref('conversation')
const raw = ref(false)
const paired = computed(() => source.value === 'conversation' && !raw.value)
const records = shallowRef([])
const cursor = ref('')
const error = ref('')
const busy = ref(false)
const query = ref('')
const onlyErrors = ref(false)
const limit = ref(100)
const following = ref(false)
let revision = 0
const errorText = row => row.error || (!['none','no_speech','canceled','cancel'].includes(row.error_class) ? row.error_class : '')

const entries = computed(() => paired.value ? dialogs(records.value, onlyErrors.value ? isError : undefined) : records.value)
const visible = computed(() => {
  const q = query.value.trim().toLowerCase()
  return entries.value.filter(row => (!onlyErrors.value || (row.rows ? row.rows.some(isError) : isError(row))) &&
    (!q || [JSON.stringify(row), title(row), routes[row.route]].join(' ').toLowerCase().includes(q)))
})
function title(row) {
  return row.msg || row.message || events[row.event] || row.event || 'Событие'
}
const formatTime = new Intl.DateTimeFormat('ru-RU', {day:'2-digit', month:'2-digit', year:'numeric',
  hour:'2-digit', minute:'2-digit', second:'2-digit', fractionalSecondDigits:3})
function timestamp(row) {
  const ms = Date.parse(row.time || row.timestamp)
  return Number.isNaN(ms) ? 'Без времени' : formatTime.format(ms)
}
async function load(mode = 'first') {
  if (busy.value && mode !== 'reset') return
  const seq = ++revision
  error.value = ''
  busy.value = true
  const older = mode === 'older' || mode === 'all'
  let pages = 0
  if (older) following.value = false
  let next = older ? cursor.value : ''
  if (mode === 'reset') {
    records.value = []
    cursor.value = ''
    query.value = ''
    onlyErrors.value = false
    raw.value = false
    following.value = false
  }
  if (!older) limit.value = 100
  try {
    do {
      const page = await post('/api', {station: props.station, action: 'logs', source: source.value, cursor: next})
      if (seq !== revision) return
      if (page.source !== source.value || (page.next && page.next === next)) throw Error('Обновите журнал.')
      records.value = next ? records.value.concat(page.rows) : page.rows
      cursor.value = next = page.next
      pages++
      if (mode === 'older') limit.value += 100
      if (mode === 'all' && next && records.value.length >= 30000) break
    } while (next && (mode === 'all' ||
      (!older && paired.value && pages < 5 && needsEarlierPage(records.value))))
  } catch (e) {
    if (seq === revision) {
      error.value = e.message
      following.value = false
    }
  } finally { if (seq === revision) busy.value = false }
}
function download() {
  const blob = new Blob(records.value.map(r => JSON.stringify(r) + '\n'), {type:'application/x-ndjson'})
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = props.station + '-' + source.value + '.jsonl'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 10000)
}
watch([() => props.station, source], () => load('reset'), {immediate:true})
watch([query, onlyErrors, raw], () => { limit.value = 100 })
const timer = setInterval(() => {
  if (following.value && !document.hidden && !busy.value) load()
}, 10000)
onUnmounted(() => { ++revision; clearInterval(timer) })
</script>

<template>
  <section class="logbook">
    <div class="log-tools" aria-label="Источник журнала">
      <WlButton v-for="(label, name) in sources" :key="name" :id="'log-' + name" size="sm"
        :variant="name === source ? 'primary' : 'secondary'" :aria-pressed="name === source"
        @click="source = name">{{ label }}</WlButton>
    </div>
    <div class="entry log-filter">
      <WlInput id="filter" v-model="query" type="search" aria-label="Поиск по загруженным записям"
        placeholder="Поиск по тексту, маршруту или ID" autocomplete="off" />
      <label><input v-model="onlyErrors" type="checkbox"> Ошибки и предупреждения</label>
    </div>
    <div class="log-tools">
      <label v-if="source === 'conversation'"><input id="log-raw" v-model="raw" type="checkbox"> Все события</label>
      <WlButton id="log-update" size="sm" :disabled="busy" @click="load()">Обновить журнал</WlButton>
      <WlButton v-if="cursor" id="log-all" size="sm" :disabled="busy" @click="load('all')">Загрузить все</WlButton>
      <WlButton v-if="records.length" id="log-file" title="Скачать загруженные записи" size="sm" :disabled="busy" @click="download">Скачать JSONL</WlButton>
      <label><input v-model="following" type="checkbox" :disabled="busy"> Следить за новыми</label>
    </div>
    <p class="help">Время местное. Поиск по загруженным записям. Обновление покажет последние события.</p>
    <p v-if="['alice','media'].includes(source)" class="help">Для системных событий доступны время, служба, место вызова и состояние. Содержимое служебных пакетов скрыто.</p>
    <p v-if="source === 'conversation'" class="help">В JSONL попадут все загруженные события, включая текст разговоров.</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p class="help" role="status">{{ busy ? 'Загрузка…' : !records.length && !error ? 'Журнал пуст.' :
      paired && records.length && !entries.length ? 'Пока нет текста реплик. Откройте «Все события» или загрузите более ранние записи.' :
      'Найдено ' + visible.length + ' из ' + entries.length }}{{ cursor ? ' · Есть более ранние записи' : '' }}</p>
    <ol v-if="paired && visible.length" class="card queue log-list dialogs">
      <li v-for="(turn, i) of visible.slice(0, limit)" :key="[turn.time,turn.request,i].join('/')">
        <div class="line">
          <strong>Запрос</strong>
          <WlTag v-if="turn.route" color="blue" size="sm">{{ routes[turn.route] || turn.route }}</WlTag>
          <span v-if="turn.elapsed_ms != null">{{ turn.elapsed_ms }} мс</span>
          <time>{{ timestamp(turn) }}</time>
        </div>
        <p v-if="turn.reason" class="help">{{ turn.reason }}</p>
        <p v-if="turn.question" class="copy question">{{ turn.question }}</p>
        <p v-else class="help">В загруженных записях нет текста запроса.</p>
        <p v-if="turn.progress && turn.progress !== turn.answer && turn.progress !== turn.speech" class="copy help">Промежуточный ответ · {{ turn.progress }}</p>
        <div class="line reply-label"><strong class="search">Ответ</strong></div>
        <p v-if="turn.answer" class="copy answer">{{ turn.answer }}</p>
        <p v-else class="help">{{ turn.canceled ? 'Запрос прерван.' : 'Текст ответа в журнале отсутствует.' }}</p>
        <p v-if="turn.speech && turn.speech !== turn.answer" class="copy help">Текст для озвучивания · {{ turn.speech }}</p>
        <dl v-if="turn.steps.length" class="timing">
          <div v-for="[name, ms] in turn.steps" :key="name"><dt>{{ name }}</dt><dd>{{ ms }} мс</dd></div>
        </dl>
        <div class="log-tools log-meta">
          <span v-if="turn.playback">{{ playback[turn.playback] || turn.playback }}</span>
          <span v-else-if="turn.canceled && turn.answer">Запрос прерван</span>
          <span v-else>Нет отчета о воспроизведении</span>
          <span v-if="turn.rows.some(isError)" class="danger">Ошибка в событиях запроса</span>
          <span v-if="turn.truncated">Сокращено в журнале</span>
          <span v-if="turn.redacted">Часть полей скрыта</span>
        </div>
        <details><summary>События запроса</summary>
          <button v-if="turn.request" type="button" class="request-link" @click="query = turn.request">{{ turn.request }}</button>
          <pre>{{ JSON.stringify(turn.rows, null, 2) }}</pre>
        </details>
      </li>
    </ol>
    <ol v-else-if="visible.length" class="card queue log-list">
      <li v-for="(row, i) of visible.slice(0, limit)" :key="[source,row.time || row.timestamp,row.request,row.event,i].join('/')">
        <div class="line">
          <strong :class="{danger: isError(row)}">{{ title(row) }}</strong>
          <WlTag v-if="row.level" :color="isError(row) ? 'red' : 'gray'" size="sm">{{ row.level }}</WlTag>
          <WlTag v-if="row.route" color="blue" size="sm">{{ routes[row.route] || row.route }}</WlTag>
          <span v-if="row.elapsed_ms != null">{{ row.elapsed_ms }} мс</span>
          <time>{{ timestamp(row) }}</time>
        </div>
        <p v-if="row.text" class="copy">{{ row.text }}</p>
        <p v-if="row.speech && row.speech !== row.text" class="copy result">{{ row.speech }}</p>
        <p v-if="row.state || row.playback" class="copy">{{ row.state || playback[row.playback] || row.playback }}</p>
        <p v-if="errorText(row)" class="danger copy">{{ errorText(row) }}</p>
        <p v-if="row.msg === 'voice_web_search'" class="copy">{{ row.completed ? 'Поиск в интернете завершен' : 'Поиск не завершен' }}</p>
        <div class="log-tools log-meta">
          <button v-if="row.request" type="button" class="request-link" @click="query = row.request" title="Показать записи этого запроса">{{ row.request }}</button>
          <span v-if="row.truncated">Сокращено в журнале</span>
          <span v-if="row.redacted">Часть полей скрыта</span>
        </div>
        <details><summary>Подробности</summary><pre>{{ JSON.stringify(row, null, 2) }}</pre></details>
      </li>
    </ol>
    <WlButton v-if="visible.length > limit" size="sm" @click="limit += 100">Показать еще</WlButton>
    <WlButton v-else-if="cursor" size="sm" id="log-older" :disabled="busy" @click="load('older')">Загрузить более ранние</WlButton>
  </section>
</template>
