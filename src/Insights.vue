<script setup>
import { ref, shallowRef, computed, watch, onUnmounted } from 'vue'
import { WlButton, WlTag } from 'legato-ui'
import { post } from './api.js'
import { pages, summarize } from './insights.js'

const props = defineProps({station:{type:String,required:true}})
const rows = shallowRef([])
const busy = ref(false), error = ref(''), next = ref(''), view = ref('routes'), shown=ref(25)
const stats = computed(()=>summarize(rows.value))
const format = new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',second:'2-digit'})
const when = t => Number.isFinite(Date.parse(t)) ? format.format(Date.parse(t)) : 'Нет времени'
const ms = n => n==null ? 'Нет данных' : n<1000 ? n+' мс' : (n/1000).toLocaleString('ru-RU',{maximumFractionDigits:2})+' с'
const failures={timeout:'Истекло время ожидания',other:'Ошибка плеера',failed:'Сбой воспроизведения'}
const tabs=computed(()=>[['routes','Маршруты'],['music','Музыка · '+stats.value.music.length],['errors','Ошибки · '+stats.value.errors.length]])
let generation=0
async function load(reset=false){
  if (busy.value && !reset) return
  const token=++generation
  if (reset) { rows.value=[]; next.value='';shown.value=25 }
  busy.value=true
  error.value=''
  try {
    const page=await pages(props.station,next.value,post,()=>token===generation)
    if (!page || token!==generation) return
    rows.value=rows.value.concat(page.rows)
    next.value=page.next
  } catch(e) { if (token===generation) error.value=e.message }
  finally { if (token===generation) busy.value=false }
}
watch(()=>props.station,()=>{view.value='routes';load(true)},{immediate:true})
watch(view,()=>{shown.value=25})
onUnmounted(()=>{generation++})
</script>
<template>
  <section class="insights" aria-label="Статистика диалогов" :aria-busy="busy">
    <div class="line">
      <h2>Диалоги и музыка</h2>
      <div class="log-tools">
        <WlButton id="insights-refresh" size="sm" :disabled="busy" @click="load(true)">Обновить</WlButton>
        <WlButton v-if="next && rows.length<30000" id="insights-older" size="sm" :disabled="busy" @click="load()">Загрузить раньше</WlButton>
      </div>
    </div>
    <p v-if="busy" role="status" class="help">Читаю журнал колонки…</p>
    <p v-if="error" role="alert" class="danger">{{ error }}</p>
    <template v-if="rows.length">
      <p class="help">{{ when(rows.at(-1).time) }} – {{ when(rows[0].time) }} · {{ next ? 'Часть журнала' : 'Весь доступный журнал' }}. Время местное.</p>
      <div class="metric-grid">
        <div class="card"><small>Запросы</small><strong>{{ stats.requests }}</strong><span>Передано ответов {{ stats.delivered }}</span></div>
        <div class="card"><small>Медиана</small><strong>{{ ms(stats.p50) }}</strong><span>До передачи ответа</span></div>
        <div class="card"><small>95-й процентиль</small><strong>{{ ms(stats.p95) }}</strong><span>Измерений {{ stats.samples }}</span></div>
        <div class="card"><small>Ошибки</small><strong :class="{danger:stats.errors.length}">{{ stats.errors.length }}</strong><span>Прервано {{ stats.canceled }} · Тишина {{ stats.silence }}</span></div>
      </div>
      <div class="log-tools" role="group" aria-label="Раздел статистики">
        <WlButton v-for="[key,name] in tabs" :key="key" :id="'insight-'+key" size="sm"
          :aria-pressed="view===key" :variant="view===key?'primary':'secondary'" @click="view=key">{{ name }}</WlButton>
      </div>
      <template v-if="view==='routes'">
        <div v-if="stats.routes.length" class="card table-wrap">
          <table>
            <thead><tr><th>Источник</th><th>Запросы</th><th>Медиана</th><th>P95</th><th>Ошибки</th></tr></thead>
            <tbody><tr v-for="r in stats.routes" :key="r.name">
              <th scope="row">{{ r.name }}<meter min="0" :max="stats.requests" :value="r.count" :aria-label="r.name"/></th>
              <td>{{ r.count }}</td><td>{{ ms(r.p50) }}</td><td>{{ ms(r.p95) }}</td><td>{{ r.errors }}</td>
            </tr></tbody>
          </table>
        </div>
        <p v-else class="empty">В этом фрагменте нет запросов.</p>
        <p class="help">Учитываются запросы с началом в загруженном журнале. Служебные вызовы и тишина исключены. Задержка измеряется до передачи ответа колонке. Начало звука может быть позже.</p>
      </template>
      <template v-else>
        <p v-if="view==='music'" class="help">История команд из диалогов. Запуск подтвержден, если колонка позже сообщила о воспроизведении того же потока.</p>
        <p v-if="!stats[view].length" class="empty">{{ view==='music'?'Нет команд плеера за этот период.':'В загруженных диалогах ошибок нет.' }}</p>
        <ul v-else class="card queue">
          <li v-for="(row,i) in stats[view].slice(0,shown)" :key="i">
            <div class="line"><WlTag size="sm" :color="view==='music'?'blue':'red'">{{ row.name }}</WlTag><time>{{ when(row.time) }}</time></div>
            <p class="copy">{{ row.question || 'Без текста' }}</p>
            <p v-if="view==='music'" class="help">{{ row.action }}{{ row.title ? ' · '+row.title : '' }} · {{ row.state }}</p>
            <p v-else class="danger">{{ Object.hasOwn(failures,row.reason) ? failures[row.reason] : row.reason }}</p>
          </li>
        </ul>
        <WlButton v-if="shown<stats[view].length" size="sm" @click="shown+=25">Показать еще</WlButton>
      </template>
    </template>
    <p v-else-if="!busy && !error" class="empty">В журнале пока нет записей.</p>
  </section>
</template>
