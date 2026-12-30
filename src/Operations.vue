<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { WlButton, WlInput, WlTag } from 'legato-ui'
import { post } from './api.js'

const props = defineProps(['station','label','section','profile','snapshot'])
const emit = defineEmits(['changed'])
const headings = { reminders:'Напоминания', pager:'Пейджер', feeds:'Источники новостей', services:'Состояние служб' }
const services = { 'station-panel':'Панель', 'station-companion-mcp':'Station Companion', tonearm:'Музыка', 'tg-mtproto-rss':'Ленты Telegram' }
const states = { active:'Работает', inactive:'Остановлена', failed:'Ошибка', absent:'Не установлена', activating:'Запускается', deactivating:'Останавливается' }
const restricted = computed(() => ['pager','feeds'].includes(props.section) && props.profile !== 'adult')
const busy = ref(false)
const data = ref(null)
const error = ref('')
const notice = ref('')
const title = ref('')
const at = ref('')
const recipient = ref('')
const message = ref('')
const minutes = ref('10')
const light = ref('15')
const pending = ref(null)
const when = t => new Date(t).toLocaleString('ru-RU',{dateStyle:'medium',timeStyle:'short'})
let disposed = false
let timer
const send = fields => post('/api',{...fields, station:props.station})

async function read() {
  const next = await send({action:props.section})
  if (!disposed) data.value = next
}
async function load() {
  if (busy.value || restricted.value || props.section === 'control') return
  busy.value = true
  error.value = ''
  pending.value = null
  try { await read() }
  catch(e) { data.value = null; error.value = e.message }
  finally { busy.value = false }
}
function ask(fields, description) {
  if (!busy.value) pending.value = {fields, description}
}
function schedule() {
  const date = new Date(at.value)
  if (!title.value.trim() || !(date.getTime() > Date.now())) {
    error.value = 'Введите текст и укажите время в будущем.'
    return
  }
  ask({action:'remind', title:title.value.trim(), at:date.toISOString().slice(0,19)+'Z'}, when(date) + ' · ' + title.value.trim())
}
function reminder(item, action) {
  const fields = {action,id:String(item.id),status:item.status,at:item.at}
  if (action === 'snooze') fields.minutes = minutes.value
  const verb = action === 'snooze' ? 'Перенести на ' + minutes.value + ' мин от текущего момента' : 'Завершить'
  ask(fields, verb + ' · ' + item.title + (item.shared ? ' · Для всех взрослых колонок' : ''))
}
function feed(item, key) {
  const state = {...item,[key]:!item[key]}
  const note = key === 'enabled' ? (state.enabled ? 'Включить' : 'Отключить') :
    (state.adult ? 'Оставить только взрослым' : 'Разрешить также детям')
  ask({action:'feed_set',name:item.name,revision:data.value.revision,
    enabled:state.enabled ? '1':'0',adult:state.adult ? '1':'0'},note + ' · ' + item.name + ' · Для всех колонок')
}
async function apply() {
  if (!pending.value || busy.value) return
  const {fields} = pending.value
  busy.value = true
  error.value = notice.value = ''
  pending.value = null
  try {
    const result = await send(fields)
    if (disposed) return
    if (fields.action === 'feed_set') {
      data.value = result
      notice.value = 'Настройки источника сохранены.'
    } else {
      if (result.ok !== true) throw Error('Нет подтверждения операции.')
      if (fields.action === 'light') {
        notice.value = 'Колонка подтвердила команду. Состояние кольца обновляется.'
        emit('changed')
        return
      }
      if (fields.action === 'remind') title.value = at.value = ''
      if (fields.action === 'pager_send') message.value = ''
      notice.value = fields.action === 'pager_send' ? 'Сообщение отправлено.' : 'Изменения сохранены.'
      try { await read() } catch { data.value = null; error.value = 'Обновите список.' }
    }
  } catch(e) { error.value = e.message }
  finally { busy.value = false }
}
onMounted(() => {
  load()
  if (props.section === 'services') timer = setInterval(() => { if (!document.hidden) load() }, 30000)
})
onUnmounted(() => { disposed = true; clearInterval(timer) })
</script>

<template>
  <section v-if="section !== 'control' || snapshot?.online" class="ops">
    <div v-if="section !== 'control'" class="heading">
      <h2>{{ headings[section] }}</h2>
      <WlButton v-if="!restricted" size="sm" :disabled="busy" @click="load">Обновить список</WlButton>
    </div>
    <p v-if="restricted" class="help">Раздел доступен только во взрослом профиле.</p>
    <div v-else-if="section === 'control'" class="card op-row">
      <strong>Ночник</strong>
      <select id="light-time" v-model="light" aria-label="На сколько включить ночник">
        <option value="15">15 минут</option><option value="30">30 минут</option><option value="60">1 час</option>
      </select>
      <WlButton id="light-on" size="sm" :disabled="busy || !snapshot.healthy" @click="ask({action:'light',mode:light}, 'Включить ночник на ' + light + ' мин')">Включить</WlButton>
      <WlButton id="light-off" size="sm" :disabled="busy || !snapshot.healthy" @click="ask({action:'light',mode:'off'},'Выключить ночник')">Выключить</WlButton>
    </div>
    <template v-else-if="section === 'reminders'">
      <form class="card op-editor" @submit.prevent="schedule">
        <WlInput id="reminder-title" v-model="title" placeholder="О чем напомнить" aria-label="Текст напоминания" maxlength="240" required/>
        <div class="log-tools">
          <input id="reminder-at" v-model="at" aria-label="Местные дата и время" type="datetime-local" required>
          <WlButton type="submit" size="sm" :disabled="busy || !title.trim() || !at">Добавить</WlButton>
        </div>
        <p class="help">Время вашего устройства. Новое напоминание получит только {{ label }}.</p>
      </form>
      <div class="log-tools">
        <label>Перенести от текущего момента на
          <select v-model="minutes"><option v-for="m of ['10','30','60']" :key="m" :value="m">{{ m }} мин</option></select>
        </label>
      </div>
    </template>
    <template v-else-if="section === 'pager' && data">
      <p class="help">Общий пейджер взрослых профилей. Сообщения остаются непрочитанными, пока вы их не отметите.</p>
      <form v-if="Object.keys(data.contacts).length" class="card op-editor"
        @submit.prevent="ask({action:'pager_send',recipient,text:message.trim()},'Отправить в Telegram · ' + data.contacts[recipient] + ' · ' + message)">
        <select v-model="recipient" aria-label="Получатель" required>
          <option value="" disabled>Получатель</option>
          <option v-for="(label, name) in data.contacts" :key="name" :value="name">{{ label }}</option>
        </select>
        <WlInput v-model="message" aria-label="Сообщение" maxlength="650" placeholder="Текст сообщения" required/>
        <WlButton type="submit" :disabled="busy || !message.trim() || !recipient">Отправить</WlButton>
      </form>
      <p v-else class="notice">Для отправки настройте бота и получателей в Station Companion.</p>
    </template>
    <p v-else-if="section === 'feeds'" class="help">Настройки общие для всех колонок. Ленты с отметкой «18+» доступны только взрослым.</p>
    <div v-if="pending" class="card op-editor op-confirm" role="group" aria-label="Подтверждение">
      <strong>{{ label }} · {{ pending.description }}</strong>
      <div class="log-tools">
        <WlButton id="op-confirm" variant="primary" size="sm" @click="apply">Подтвердить</WlButton>
        <WlButton id="op-cancel" size="sm" @click="pending = null">Отмена</WlButton>
      </div>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
    <p v-if="busy" class="help">Обновление…</p>
    <ul v-if="data && !restricted" class="card queue">
      <template v-if="section==='services'">
        <li class="line"><strong>Мост</strong><span>{{ snapshot?.online ? snapshot.version : 'Нет связи' }}</span></li>
        <li class="line"><strong>Устройство</strong><span>{{ snapshot?.hardware || 'Нет данных' }}</span>
          <span v-if="snapshot?.hardware && !snapshot.healthy" class="danger">Сбой</span>
        </li>
        <li v-for="(state,name) in data.services" :key="name" class="line">
          <strong>{{ services[name] || name }}</strong><code>{{ name }}</code>
          <span :class="{danger:state==='failed'}">{{ states[state] || 'Нет данных' }}</span>
        </li>
      </template>
      <template v-else-if="section==='feeds'">
        <li v-for="item in data.feeds" :key="item.name" class="op-row">
          <div class="grow"><strong>{{ item.name }}</strong><p class="help">{{ item.rubric }}</p></div>
          <WlButton size="sm" :aria-pressed="item.enabled" :disabled="busy" :variant="item.enabled ? 'primary':'secondary'"
            @click="feed(item,'enabled')">{{ item.enabled ? 'Включен' : 'Отключен' }}</WlButton>
          <WlButton size="sm" :aria-pressed="item.adult" :disabled="busy" @click="feed(item,'adult')">{{ item.adult ? '18+' : 'Для всех' }}</WlButton>
        </li>
        <li v-if="!data.feeds.length" class="help">Источники не настроены.</li>
      </template>
      <template v-else>
        <li v-if="!data.items.length" class="help">{{ section==='pager' ? 'Нет непрочитанных сообщений.' : 'Нет активных напоминаний.' }}</li>
        <li v-for="item in data.items" :key="item.id">
          <div class="line">
            <template v-if="section==='reminders'">
              <WlTag size="sm" :color="item.status==='fired'?'blue':'gray'">{{ item.status==='fired'?'Сработало':'Запланировано' }}</WlTag>
              <span v-if="item.shared">Общее</span>
            </template>
            <strong v-else>{{ item.sender_name }}</strong>
            <time>{{ when(item.at || item.created_at) }}</time>
          </div>
          <p class="copy">{{ item.title || item.text }}</p>
          <div class="log-tools">
            <template v-if="section==='reminders'">
              <WlButton size="sm" :disabled="busy" @click="reminder(item,'complete')">Завершить</WlButton>
              <WlButton size="sm" :disabled="busy" @click="reminder(item,'snooze')">Перенести</WlButton>
            </template>
            <WlButton v-else size="sm" :disabled="busy" @click="ask({action:'pager_read',id:String(item.id)},'Отметить прочитанным · ' + item.sender_name)">Прочитано</WlButton>
          </div>
        </li>
        <li v-if="data.more" class="help">Показаны ближайшие 100 напоминаний.</li>
      </template>
    </ul>
  </section>
</template>
