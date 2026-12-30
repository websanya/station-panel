import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createPanel } from '../src/panel.js'

const fleet = [{id:'a', enabled:true}, {id:'b', enabled:true}, {id:'c', enabled:false}]
const snapshot = (...items) => ({ online:true, available:true, items })
function fake(handler) {
  return createPanel(async (path, body) => {
    if (path === '/fleet') return fleet
    assert.equal(path, '/api')
    assert.notEqual(body.station, 'c')
    return handler(body)
  })
}

test('failed or late polls cannot replace a completed write', async () => {
  for (const fail of [true,false]) {
    const reply = Promise.withResolvers()
    let count = 0
    const ui = fake(({station,action}) => {
      if (station !== 'a') return snapshot()
      if (action === 'list') return ++count === 1 ? snapshot() : reply.promise
      return snapshot({id:'updated'})
    })
    await ui.refresh()
    const old = ui.refresh()
    const d = ui.current.value
    d.text = 'Test'
    await ui.send(d)
    if (fail) reply.reject(Error('offline'))
    else reply.resolve(snapshot())
    await old
    assert.equal(d.snapshot.items[0].id,'updated')
  }
})

test('switch during submit, duplicate submit, offline and disabled stations', async () => {
  const reply = Promise.withResolvers()
  const writes = []
  const ui = fake(cmd => {
    if (cmd.action === 'list') {
      if (cmd.station === 'b') throw Error('offline')
      return snapshot()
    }
    writes.push(cmd)
    return reply.promise
  })
  await ui.refresh()
  const [a,b,c] = ui.fleet.value
  a.text = 'first'
  const first = ui.send(a)
  await ui.send(a)
  ui.selected.value = b.id
  b.text = 'second'
  b.action = 'search'
  await ui.send(b)
  await ui.mutate(a,{ action:'delete', id:'bad' })
  reply.resolve(snapshot())
  await first
  assert.equal(writes.length,1)
  assert.equal(writes[0].station,'a')
  assert.equal(a.text,'')
  assert.equal(b.text,'second')
  assert.equal(b.notice,'')
  assert.equal(b.snapshot.online,false)
  assert.equal(c.snapshot,null)
})

test('lost response retains the request ID across refresh and station switches', async () => {
  const writes = []
  const ui = fake(cmd => {
    if (cmd.action === 'list') return snapshot()
    writes.push(cmd)
    if (writes.length === 1) throw Error('retry')
    return snapshot()
  })
  await ui.refresh()
  const d = ui.current.value
  d.text = '  find  '
  d.action = 'search'
  await ui.send(d)
  assert.equal(d.failed,true)
  ui.selected.value = 'b'
  await ui.refresh()
  ui.selected.value = 'a'
  await ui.send(d)
  d.text = 'find'
  await ui.send(d)
  assert.match(writes[0].id,/^[a-f0-9]{32}$/)
  assert.deepEqual(writes[1],writes[0])
  assert.equal(writes[1].text,'find')
  assert.notEqual(writes[2].id,writes[1].id)
  assert.equal(d.text,'')
})

test('only four list requests run at a time and the first load is retryable', async () => {
  let first = true, live = 0, peak = 0
  const ui = createPanel(async path => {
    if (first) { first = false; throw Error('retry') }
    if (path === '/fleet') return Array.from({length:10},(_,i) => ({ id:String(i), enabled:true }))
    peak = Math.max(peak,++live)
    await new Promise(resolve => setImmediate(resolve))
    live--
    return snapshot()
  })
  await ui.refresh()
  assert.ok(ui.error.value)
  await ui.refresh()
  assert.ok(!ui.error.value)
  assert.equal(peak,4)
  assert.ok(ui.fleet.value.every(d => d.snapshot.online))
})
