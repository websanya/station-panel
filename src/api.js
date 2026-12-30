export async function post(path, body = {}) {
  const res = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Panel': '1' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(12000),
    redirect: 'error'
  }).catch(() => { throw Error('Нет ответа от сервера. Попробуйте еще раз.') })
  if (!res.ok) {
    if (path === '/login') {
      throw Error(res.status === 401 ? 'Неверный пароль.' : 'Попробуйте войти через минуту.')
    }
    if (res.status === 401) {
      location.replace('/')
      throw Error('Сеанс завершен.')
    }
    if (['preferences','set_preferences','audio_status','set_volume','set_output','clock','ring'].includes(body.action)) {
      if (res.status === 409 && body.action === 'set_preferences') throw Error('Настройки изменились. Загрузите их заново.')
      if (res.status === 409) throw Error('Колонка занята. Повторите позже.')
      if (res.status === 400) throw Error('Проверьте значения настроек.')
      if (res.status === 503) throw Error('Эта функция сейчас недоступна на колонке.')
      throw Error('Нет подтверждения от колонки. Обновите данные перед повтором.')
    }
    if (['reminders','remind','complete','snooze','pager','pager_read','pager_send','feeds','feed_set','light','services'].includes(body.action)) {
      if (res.status === 403) throw Error('Для этого действия нужен взрослый профиль или настроенный получатель.')
      if (res.status === 409) throw Error('Запись уже изменилась. Обновите список.')
      if (res.status === 400) throw Error('Проверьте поля и время напоминания.')
      if (body.action === 'light') throw Error('Колонка не подтвердила смену режима. Проверьте состояние кольца.')
      if (body.action === 'pager_send') throw Error('Нет подтверждения доставки. Проверьте переписку перед повтором.')
      throw Error('Служба управления недоступна. Обновите список.')
    }
    if (body.action === 'logs') {
      if (res.status === 409) throw Error('Журнал сменился. Обновите его и повторите загрузку.')
      if (res.status === 404) throw Error('На колонке нет этого журнала.')
      if (res.status === 429) throw Error('Журнал уже читается. Повторите через несколько секунд.')
      throw Error('Не удалось прочитать журнал. Проверьте связь с колонкой и версию моста.')
    }
    if (body.action === 'set_profile') {
      if (res.status === 409) throw Error('Профиль изменился. Проверьте его и повторите выбор.')
      throw Error('Не удалось подтвердить смену профиля. Обновите данные.')
    }
    if (res.status === 409) throw Error('Очередь заполнена. Удалите старую запись.')
    if (res.status === 400) throw Error('Проверьте текст или обновите список.')
    throw Error('Нет ответа от колонки. Обновите список перед повтором.')
  }
  return res.json()
}
