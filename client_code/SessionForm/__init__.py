from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server

class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_data()

  def refresh_data(self):
    """Метод периодического обновления экрана текущей сессии"""
    # 1. Запрашиваем массив активных транзакций с сервера
    active_sessions = anvil.server.call('get_active_transactions')

    if not active_sessions:
      # Если активных зарядок нет — скрываем карточку и пишем заглушку
      # (Убедись, что у тебя ColumnPanel карточки назван card_layout)
      self.card_layout.visible = False
      self.label_info.text = "У вас нет активных зарядных сессий в данный момент."
      self.label_energy.visible = False
      self.button_1.visible = False
      return

    # 2. Если сессия есть, берем данные (для водителя актуальна его первая сессия)
    session = active_sessions[0]

    self.card_layout.visible = True
    self.label_energy.visible = True
    self.button_1.visible = True

    # 3. Раскладываем данные по элементам карточки
    station = session.get('stationId', 'Неизвестно')
    connector = session.get('connectorId', 'Неизвестно')
    time = session.get('startTime', '')

    self.label_info.text = f"Станция: {station}\nКоннектор: {connector}\nНачата: {time}"
    self.label_energy.text = f"Залито энергии: {session.get('totalKwh', 0)} кВт·ч"

    # Сохраняем ID транзакции прямо в свойствах формы, чтобы кнопка СТОП знала, что гасить
    self.current_station_id = session['stationId']
    self.current_trans_id = session['transactionId']

  @handle("button_1", "click")
  def button_1_click(self, **event_args):
    """Обработчик нажатия кнопки СТОП с двухконтурным подтверждением"""
    # Защита от случайного клика: модальное окно верификации
    user_confirmed = confirm(
      text=f"Вы действительно хотите принудительно остановить текущую зарядную сессию?",
      title="Предупреждение об остановке",
      large=False,
      buttons=[("Да, остановить", True), ("Отмена", False)]
    )

    if not user_confirmed:
      return # Нажали отмену — зарядка продолжается

    # Блокируем кнопку на время тяжелого RPC-запроса к CitrineOS
    self.button_1.text = "⌛ Останавливаю..."
    self.button_1.enabled = False

    try:
      # Отправляем команду на сервер
      success = anvil.server.call('stop_session_for_station', self.current_station_id, self.current_trans_id)
      if success:
        Notification("Зарядная сессия успешно завершена", title="Успех", style="success").show()
        self.refresh_data() # Перерисовываем экран (карточка скроется)
      else:
        alert("Не удалось остановить сессию. Проверьте статус подключения зарядной станции.")
    except Exception as e:
      alert(f"Ошибка связи с сервером: {e}")
    finally:
      self.button_1.text = "СТОП"
      self.button_1.enabled = True
