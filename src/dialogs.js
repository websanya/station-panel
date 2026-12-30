import { timeline } from './timing.js'

// The journal arrives newest first. Only the station-facing response is an answer.
const clean = value => typeof value === 'string' ? value.trim() : ''
const usable = value => clean(value) && clean(value) !== '[скрыто]'
const words = row => usable(row?.text) ? clean(row.text) : clean(row?.speech) || clean(row?.text)

export function dialogs(records, includeFailure = () => false) {
  const groups = new Map()
  for (const row of records) {
    const key = usable(row.session) && usable(row.request)
      ? JSON.stringify([row.session, row.request]) : row
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(row)
  }

  const result = []
  for (const rows of groups.values()) {
    const start = rows.find(row => row.event === 'request')
    const question = rows.find(row => row.event === 'transcript' && words(row)) ||
      rows.find(row => row.event === 'request' && words(row))
    const answer = rows.find(row => row.event === 'response' && row.delivered === true && words(row))
    const final = answer || rows.find(row => row.event === 'response' && row.delivered === true)
    const progress = rows.find(row => row.event === 'progress' && row.delivered === true && words(row))
    if (!question && !answer && !progress && !rows.some(includeFailure)) continue

    result.push({
      rows, ...timeline(rows), time: (start || question || answer || progress || rows[0]).time, request: rows[0].request,
      question: words(question), answer: words(answer), speech: clean(answer?.speech),
      progress: words(progress), elapsed_ms: final?.elapsed_ms,
      route: final?.route || rows.find(row => row.event === 'route' && row.route)?.route ||
        rows.find(row => row.route)?.route,
      playback: rows.find(row => row.playback)?.playback,
      canceled: rows.some(row => row.event === 'cancel' || row.playback === 'canceled'),
      truncated: rows.some(row => row.truncated), redacted: rows.some(row => row.redacted)
    })
  }
  return result
}

export function needsEarlierPage(rows) {
  const turns = dialogs(rows)
  return !turns.some(turn => usable(turn.question) && usable(turn.answer))
}
