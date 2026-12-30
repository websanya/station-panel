const reasons = {
  panel_preference:'Маршрут выбран в панели',
  local_inbox:'Сообщения и фоновые задачи', dialogue_resume:'Продолжение прерванного ответа',
  protected_input:'Запрос с ограничением внешних инструментов', bridge_recovery:'Восстановление моста',
  bridge_diagnostics:'Диагностика моста', bridge_configuration:'Настройка моста',
  airplay:'Управление AirPlay', airplay_media:'Музыка через AirPlay', playback:'Команда плееру',
  dialogue_retry:'Повтор ответа', dialogue_reset:'Новый разговор', external_media:'Музыкальный запрос',
  speaker_control:'Управление колонкой', dialogue:'Продолжение разговора', conversation:'Разговорный вопрос',
  default:'Маршрут по умолчанию', classifier_error:'Ошибка классификатора', classifier:'Выбор классификатора',
  rule:'Правило маршрутизации', native_timer:'Таймер или проверка таймера', native_service:'Команда Яндекса',
  native_refusal:'Яндекс не смог ответить', ambiguous_target:'Неясно, каким устройством управлять',
  missing_target:'Нужно уточнить устройство', explanation:'Вопрос с просьбой объяснить',
  home_disabled:'Умный дом не подключен', local_thanks:'Локальная благодарность после ответа',
  local_farewell:'Локальное прощание', nightlight:'Управление ночником',
  nightlight_unavailable:'Сервис ночника недоступен'
}

export function timeline(rows) {
  const phase = name => rows.find(r => r.event === 'timing' && r.phase === name)
  const source = phase('fallback')?.reason || phase('routing')?.reason
  const recognition = rows.find(r => r.event === 'transcript')
  const steps = [
    ['До распознавания',recognition?.elapsed_ms],
    ['Выбор маршрута',phase('routing')?.duration_ms],
    ['Модель и инструменты',phase('model')?.duration_ms],
    ['Подготовка речи',phase('synthesis')?.duration_ms],
    ['Длина аудио',phase('audio')?.duration_ms]
  ].filter(([,ms]) => Number.isFinite(ms) && ms > 0)
  return {reason: reasons[source] || source, steps}
}
