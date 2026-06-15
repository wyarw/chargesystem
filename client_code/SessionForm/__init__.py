from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server
import anvil.users

class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_data()

  def refresh_data(self):
    """Метод периодического обновления экрана текущей сессии (каждые 5 секунд)"""
    try:
      # 1. Запрашиваем данные с сервера (Бэкенд сам отфильтрует по роли)
      data_list = anvil.server.call('get_active_transactions')
    except Exception as e:
      print(f"Ошибка вызова сервера: {e}")
      return

    # Очищаем карточку перед перерисовкой, чтобы данные не дублировались при тиках таймера
    self.card_1.clear()

    if not data_list:
      # Активных сессий нет — пишем заглушку
      lbl_empty = Label(text="У вас нет активных зарядных сессий в данный момент.", align="center")
      self.card_1.add_component(lbl_empty)
      return

    # 2. Пошаговый обход сессий (Для пользователя — 1 итерация, для админа — список карточек)
    for session in data_list:
      station = session.get('stationId', 'Неизвестно')
      connector = session.get('connectorId', 'Неизвестно')
      time = session.get('startTime', '')
      kwh = session.get('totalKwh', 0)

      # Формируем человекочитаемый текст
      current_user = anvil.users.get_user()
      if current_user and current_user['role'] == 'Admin':
        driver_email = session.get('user_email', 'Неизвестный аккаунт')
        info_text = f"⚡ Станция: {station} | Коннектор: {connector}\n👤 Водитель: {driver_email}\n📅 Начата: {time}\n🔋 Потреблено: {kwh} кВт·ч"
      else:
        info_text = f"⚡ Станция: {station} | Коннектор: {connector}\n📅 Начата: {time}\n🔋 Потреблено: {kwh} кВт·ч"

      # Создаем текстовый лейбл динамически с правильным свойством переноса слов
      lbl_info = Label(text=info_text, wrap="spaces")
      self.card_1.add_component(lbl_info)

      # Создаем кнопку СТОП динамически для конкретной сессии
      btn_stop = Button(text="СТОП", role="secondary-color", align="center")

      # Инкапсулируем параметры OCPP транзакции в тег кнопки
      btn_stop.tag.station_id = session['stationId']
      btn_stop.tag.trans_id = session['transactionId']

      # Привязываем функцию клика через стандартный обработчик Anvil
      btn_stop.set_event_handler('click', self.dynamic_btn_stop_click)
      self.card_1.add_component(btn_stop)

      # Добавляем визуальный разделитель между сессиями
      self.card_1.add_component(Spacer(height=25))

  def dynamic_btn_stop_click(self, sender, **event_args):
    """Универсальный обработчик для динамических кнопок СТОП с защитой от случайного клика"""
    station_id = sender.tag.station_id
    trans_id = sender.tag.trans_id

    user_confirmed = confirm(
      text=f"Вы действительно хотите принудительно остановить текущую зарядную сессию?",
      title="Предупреждение об остановке",
      large=False,
      buttons=[("Да, остановить", True), ("Отмена", False)]
    )

    if not user_confirmed:
      return # Отмена операции

    # Блокируем конкретную кнопку, на которую нажал пользователь/админ
    sender.text = "⌛ Стоп..."
    sender.enabled = False

    try:
      # Отправляем команду на сервер для гашения конкретного транзакционного ID
      success = anvil.server.call('stop_session_for_station', station_id, trans_id)
      if success:
        Notification("Зарядная сессия успешно завершена", title="Успех", style="success").show()
        self.refresh_data() # Мгновенно перерисовываем экран
      else:
        alert("Не удалось остановить сессию. Проверьте статус подключения зарядной станции.")
    except Exception as e:
      alert(f"Ошибка связи с сервером: {e}")
    finally:
      sender.text = "СТОП"
      sender.enabled = True

  @handle("timer_1", "tick")
  def timer_1_tick(self, **event_args):
    """Автоматический тикер, обновляющий киловатты каждые 5 секунд"""
    self.refresh_data()
