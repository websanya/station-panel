import test from 'node:test'
import assert from 'node:assert/strict'
import { summarize, pages, problem } from '../src/insights.js'

const row=(request,event,extra={},ms=0)=>({session:'first',request,event,time:new Date(100000+ms).toISOString(),...extra})
const start=(id,text='',extra={},ms=0)=>row(id,'request',{kind:'VoiceInput',text,...extra},ms)
const answer=(id,route,elapsed_ms,extra={})=>row(id,'response',{route,elapsed_ms,delivered:true,...extra})

test('Count only recoverable requests and use the final delivered response',()=>{
  const result=summarize([
    answer('a','llm',1800),row('a','progress',{elapsed_ms:100,delivered:true}),
    row('a','cloud_response',{elapsed_ms:12,text:'unused'}),start('a','Вопрос'),
    answer('a','yandex',220,{session:'second'}),start('a','Еще вопрос',{session:'second'}),
    start('b','Третий'),answer('x','llm',50),row('service','request',{kind:'Status'}),
    start('[скрыто]','Не объединять'),start('','Не учитывать'),
    row('d','playback',{playback:'no_speech',error_class:'none'}),start('d'),
    row('c','playback',{playback:'canceled',error_class:'canceled'}),start('c'),
    row('e','playback',{playback:'error',error_class:'timeout',route:'llm'}),start('e','Долгий запрос')
  ])
  assert.equal(result.requests,5)
  assert.equal(result.canceled,1)
  assert.equal(result.silence,1)
  assert.equal(result.delivered,2)
  assert.equal(result.samples,2)
  assert.equal(result.p50,220)
  assert.equal(result.p95,1800)
  assert.equal(result.errors.length,1)
  assert.equal(result.errors[0].reason,'timeout')
  assert.equal(result.routes.find(r=>r.name==='ChatGPT').errors,1)
  assert.equal(result.routes.find(r=>r.name==='Яндекс').p95,220)
  assert.equal(summarize([]).p95,null)
  assert.equal(problem({error_class:'no_speech'}),false)
  assert.equal(problem({msg:'voice_web_search',completed:false}),true)
})

test('No playback claims from intent, delivery alone, or a stale player snapshot',()=>{
  const tag='c'.repeat(32)
  const play=(id,ms)=>row(id,'media',{kind:'audio_play',route:'external_media',reason:tag,delivered:true,text:'Песня'},ms)
  const state=(ms,reason=tag)=>row('next','media_state',{kind:'Playing',reason},ms)
  const base=[play('m',1000),start('m','Включи радио')]
  for (const extra of [[],[state(1000)],[state(0)],[state(2000,'d'.repeat(32))],[state(92000)],
    [state(2000),row('s','media',{kind:'audio_stop',delivered:true},1700)]]) {
    const {music}=summarize([...extra,...base])
    assert.equal(music.length,1)
    assert.equal(music[0].state,'Команда передана')
  }
  const retried=summarize([state(2500),play('r',2000),start('r','Еще раз',{},1900),...base])
  assert.deepEqual(retried.music.map(r=>r.state),['Плеер подтвердил поток','Команда передана'])
  const legacy=summarize([answer('night','external_media',100),start('night','Включи ночник'),
    answer('song','yandex',150),start('song','Включи музыку')])
  assert.equal(legacy.music.length,1)
  assert.equal(legacy.music[0].state,'Нет данных о запуске')
  assert.ok(legacy.routes.some(r=>r.name==='Ночник'))
})
test('Bounded pagination, split dialogue, changed station and repeated cursors',async()=>{
  const post=async(path,{station,source,cursor})=>{
    assert.equal(path,'/api')
    assert.equal(station,'a')
    assert.equal(source,'conversation')
    return {source,rows:cursor?[start('a','Запрос')]:[answer('a','llm',125)],next:cursor?'':'page'}
  }
  const first=await pages('a','',post,()=>true,1)
  assert.equal(first.next,'page')
  assert.equal(summarize(first.rows).requests,0)
  assert.equal(summarize((await pages('a','',post,()=>true)).rows).p50,125)
  assert.equal(await pages('a','',post,()=>false),null)
  await assert.rejects(pages('a','',async()=>({source:'conversation',rows:[],next:'repeat'}),()=>true))
  await assert.rejects(pages('a','',async()=>({source:'bridge',rows:[],next:''}),()=>true))
})
