import { dialogs } from './dialogs.js'

export const providers = {
  llm: 'ChatGPT', yandex: 'Яндекс', local: 'На колонке', home: 'Умный дом',
  external_media: 'Медиасервис', nightlight: 'Ночник', airplay: 'AirPlay',
  music: 'Музыка', playback: 'Плеер', clarify: 'Уточнение', inbox: 'Уведомления'
}
export function problem(row) {
  return ['ERROR','WARN','WARNING','FATAL'].includes(row.level) ||
    Boolean(row.error) || !!(row.error_class && !['none','cancel','canceled','no_speech'].includes(row.error_class)) ||
    ['error','failed'].includes(row.playback) || (row.msg === 'voice_web_search' && row.completed === false)
}
const commands = { audio_play:'Запуск аудио', music_play:'Музыка', radio_play:'Радио', player_pause:'Пауза',
  audio_stop:'Остановка', player_next:'Следующий трек', player_previous:'Предыдущий трек', player_resume:'Продолжение' }
const isMusic = text => /(?:музык[ауи]|эпп?л мьюзик|apple music|радио|плейлист|трек|песн[юия]|альбом|эфир)/iu.test(text)
const validID = id => typeof id === 'string' && id && id !== '[скрыто]'
const tag = id => typeof id === 'string' && /^[0-9a-f]{32}$/.test(id)
function distribution(values) {
  const sorted = values.slice().sort((a,b) => a-b)
  const quantile = p => sorted.length ? sorted[Math.ceil(sorted.length*p)-1] : null
  return { p50:quantile(.5), p95:quantile(.95), samples:sorted.length }
}

export function summarize(records) {
  const routes = new Map(), errors = [], music = [], latencies = [], confirmed = new Set()
  let requests=0, silence=0, canceled=0, delivered=0
  // A later snapshot can confirm only the most recent dispatch. A retry or
  // stop supersedes it, even when the station reuses the same stream ID.
  let pending
  const events = records.filter(r=>r.event==='media' || r.event==='media_state').reverse()
    .sort((a,b)=>Date.parse(a.time)-Date.parse(b.time))
  for (const row of events) {
    if (row.event==='media' && row.delivered===true) {
      pending=['audio_play','music_play','radio_play','player_resume'].includes(row.kind) && tag(row.reason) ? row : null
    } else if (pending && row.event==='media_state' && row.kind==='Playing') {
      const delta=Date.parse(row.time)-Date.parse(pending.time)
      if (pending.reason===row.reason && delta>0 && delta<=90000) confirmed.add(pending)
      if (delta>0) pending=null
    }
  }
  const correlated = records.filter(r=>validID(r.session) && validID(r.request))
  for (const t of dialogs(correlated,()=>true)) {
    const start = t.rows.find(r=>r.event==='request')
    if (!start) continue
    const media=t.rows.filter(r=>r.event==='media' && r.delivered===true && Object.hasOwn(commands,r.kind))
    const failed=t.rows.find(problem)
    if (t.rows.some(r=>r.playback==='no_speech') && !failed) { silence++; continue }
    if (!t.question && !media.length && !['VoiceInput','SpeechInput'].includes(start.kind)) continue
    const lamp = t.rows.some(r=>['nightlight','nightlight_unavailable'].includes(r.reason)) || /ночник|подсветк|рассвет/iu.test(t.question)
    const key = lamp && t.route==='external_media' ? 'nightlight' : t.route
    const name=Object.hasOwn(providers,key) ? providers[key] : 'Другой маршрут'
    const group=routes.get(name) || {name,count:0,errors:0,wait:[]}
    group.count++
    routes.set(name,group)
    requests++
    if (failed) {
      group.errors++
      errors.push({time:t.time,question:t.question,name,reason:failed.error_class || failed.error || 'Ошибка ответа'})
    } else if (t.canceled) canceled++
    if (t.rows.some(r=>r.event==='response' && r.delivered===true)) {
      delivered++
      if (Number.isFinite(t.elapsed_ms) && t.elapsed_ms>=0) {
        latencies.push(t.elapsed_ms)
        group.wait.push(t.elapsed_ms)
      }
    }
    for (const row of media) {
      music.push({time:row.time,name,question:t.question,title:row.text || '',action:commands[row.kind],
        state:confirmed.has(row)?'Плеер подтвердил поток':'Команда передана'})
    }
    if (!media.length && !lamp && (['music','playback','airplay'].includes(t.route) ||
        ['external_media','yandex'].includes(t.route) && isMusic(t.question))) {
      music.push({time:t.time,name,question:t.question,title:'',action:'Запрос',
        state:failed?'Ошибка':t.canceled?'Прерван':'Нет данных о запуске'})
    }
  }
  music.sort((a,b)=>Date.parse(b.time)-Date.parse(a.time))
  return {requests,silence,canceled,delivered,errors,music,...distribution(latencies),
    routes:[...routes.values()].sort((a,b)=>b.count-a.count).map(({wait,...r})=>({...r,...distribution(wait)}))}
}

export async function pages(station, cursor, post, current, pageLimit=5) {
  const seen=new Set(), rows=[]
  let next=cursor
  for (let i=0;i<pageLimit;i++) {
    seen.add(next)
    const p=await post('/api',{action:'logs',source:'conversation',station,cursor:next})
    if (!current()) return null
    if (p.source!=='conversation'||!Array.isArray(p.rows)||typeof p.next!=='string'||(p.next&&seen.has(p.next))) {
      throw Error('Журнал изменился. Обновите статистику.')
    }
    rows.push(...p.rows)
    next=p.next
    if (!next) break
  }
  return {rows,next}
}
