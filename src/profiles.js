import { ref, shallowRef } from 'vue'

export const labels = { adult: 'Взрослый', child: 'Детский' }

export function useProfiles(post) {
  const values = shallowRef({})
  const pending = ref(null)
  const busy = ref(false)
  const feedback = ref(null)
  let revision = 0

  async function load() {
    if (busy.value) return
    const seq = ++revision
    try {
      const result = await post('/api', {action: 'profiles'})
      if (seq === revision) values.value = result.profiles
    } catch {
      if (seq === revision) values.value = {}
    }
  }

  function choose(station, profile) {
    const current = values.value[station]
    if (busy.value || !current?.revision) return
    feedback.value = null
    pending.value = current.profile === profile ? null : {
      station, profile, expected: current.profile, revision: current.revision
    }
  }

  async function save(station) {
    const change = pending.value
    if (busy.value || change?.station !== station) return
    busy.value = true
    ++revision
    try {
      if (change.revision !== values.value[station]?.revision) {
        throw Error('Профиль изменился. Проверьте его и повторите выбор.')
      }
      const result = await post('/api', {action: 'set_profile', ...change})
      values.value = {...values.value, [station]: result.profiles[station]}
      feedback.value = {station, message: 'Профиль изменен.'}
    } catch (e) {
      feedback.value = {station, message: e.message, error: true}
    } finally {
      pending.value = null
      busy.value = false
      await load()
    }
  }

  return { values, pending, busy, feedback, choose, save, load }
}
