import test from 'node:test'
import assert from 'node:assert/strict'
import { dialogs, needsEarlierPage } from '../src/dialogs.js'

const event = (event, data = {}) => ({session:'s', request:'turn', event, ...data})
const empty = ['playback','response','cloud_response','request'].map(name => event(name, {request:'empty'}))
const voice = [
  event('playback', {playback:'ended', elapsed_ms:4500}),
  event('response', {text:'Готово', speech:'Уже готово', delivered:true, elapsed_ms:1500}),
  event('response', {text:'Облако', delivered:false, elapsed_ms:1498}),
  event('progress', {text:'Жду', delivered:true}),
  event('route', {route:'llm'}),
  event('transcript', {text:'Готово?'}),
  event('request', {kind:'VoiceInput', time:'2026-01-01T10:00:00Z'})
]

test('a blank page followed by a split turn produces a single question and delivered reply', () => {
  const page = [...empty, ...voice.slice(0,4)]
  assert.deepEqual(dialogs(empty), [])
  assert.equal(needsEarlierPage(empty), true)
  assert.equal(needsEarlierPage(page), true)
  const records = page.concat(voice.slice(4))
  assert.equal(needsEarlierPage(records), false)
  const result = dialogs(records)
  assert.equal(result.length, 1)
  const [turn] = result
  assert.equal(turn.time, voice.at(-1).time)
  assert.equal(turn.question,'Готово?')
  assert.equal(turn.answer,'Готово')
  assert.equal(turn.speech,'Уже готово')
  assert.equal(turn.elapsed_ms,1500)
  assert.equal(turn.playback,'ended')
  assert.equal(turn.progress,'Жду')
  assert.equal(turn.route,'llm')
  assert.deepEqual(turn.rows, voice)
  assert.deepEqual(records, [...empty, ...voice])
})

test('interleaved sessions with reused request ids never exchange responses', () => {
  const other = {session:'other'}
  const result = dialogs([
    event('response', {...other, delivered:true, speech:'Завтра'}),
    ...voice,
    event('request', {...other, kind:'TextInput', text:'Когда?'})
  ])
  assert.deepEqual(result.map(r => [r.question,r.answer]), [['Когда?','Завтра'],['Готово?','Готово']])
  for (const key of ['session','request']) {
    for (const missing of [undefined, '', '[скрыто]']) {
      const split = dialogs([voice[1],voice[5]].map(row => ({...row,[key]:missing})))
      assert.equal(split.length,2)
      assert.ok(split.every(row => !row.question || !row.answer))
    }
  }
})

test('a canceled request cannot acquire a reply from progress, a cloud event or an undelivered response', () => {
  const [turn] = dialogs([
    event('cancel'), event('response',{delivered:true, text:'  ', elapsed_ms:530}),
    event('cloud_response',{text:'Черновик'}), voice[2],voice[3],voice[5]
  ])
  assert.equal(turn.question,'Готово?')
  assert.equal(turn.answer,'')
  assert.equal(turn.elapsed_ms,530)
  assert.equal(turn.canceled,true)
  assert.equal(turn.progress,'Жду')
})

test('a masked exchange does not stop loading and error-only rows remain inspectable', () => {
  const masked = [
    event('response', {delivered:true, text:'[скрыто]'}),
    event('transcript', {text:'[скрыто]'})
  ]
  assert.equal(needsEarlierPage(masked), true)
  assert.equal(dialogs(masked)[0].answer, '[скрыто]')
  const failure = event('playback', {playback:'error', error_class:'timeout', request:undefined})
  assert.deepEqual(dialogs([failure], row => !!row.error_class)[0].rows, [failure])
})
