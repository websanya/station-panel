import assert from 'node:assert/strict'
import { test } from 'node:test'
import { useProfiles } from '../src/profiles.js'

test('confirmation scoped to the selected device, old reads cannot overwrite a change', async () => {
  const delayed = Promise.withResolvers()
  let calls = 0
  let writes = 0
  const p = useProfiles(async (_,body) => {
    if (body.action === 'profiles' && ++calls === 2) return delayed.promise
    if (body.action === 'set_profile') {
      assert.deepEqual(body,{station:'a',profile:'child',expected:'adult',action:'set_profile',revision:'1'})
      writes++
    }
    return {profiles:{a:writes ? {profile:'child',revision:'2'} : {profile:'adult',revision:'1'}}}
  })
  await p.load()
  const old = p.load()
  p.choose('a','child')
  await p.save('b')
  assert.equal(writes,0)
  await Promise.all([p.save('a'),p.save('a')])
  delayed.resolve({profiles:{a:{profile:'adult',revision:'1'}}})
  await old
  assert.equal(writes,1)
  assert.equal(p.values.value.a.profile,'child')
})
test('unavailable storage and changed revision never authorize a stale action',async () => {
  let n = 0
  const p = useProfiles(async (_,body) => {
    assert.equal(body.action,'profiles')
    if (++n > 2) throw Error()
    return {profiles:{a:{profile:'child',revision:String(n)}}}
  })
  await p.load()
  p.choose('a','adult')
  await p.load()
  await p.save('a')
  assert.ok(p.feedback.value.error)
  assert.deepEqual(p.values.value,{})
})
