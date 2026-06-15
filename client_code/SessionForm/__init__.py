from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server

class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_data()

  def refresh_data(self):
    """Метод периодического обновления экрана текущей сессии (каждые 5 секунд)"""
    # 1. Запрашиваем данные с сервера (Бэкенд сам отфильтрует по роли!)
    data_list = anvil.server.call('get_active_transactions')
  
    # Очищаем карточку перед перерисовкой, чтобы данные не дублировались при тиках таймера
    self.card_1.clear()
  
    if not data_list:
      # Активных сессий нет — пишем заглушку и скрываем управляющие элементы
      lbl_empty = Label(text="У вас нет активных зарядных сессий в данный момент.", align="center")
      self.card_1.add_component(lbl_empty)
      return
  
      # 2. Так как бэкенд всегда возвращает массив (list), мы обходим его в цикле
      # Для пользователя цикл выполнится 1 раз (его сессия), для админа — выведет карточки для всех машин
    for session in data_list:
      station = session.get('stationId', 'Неизвестно')
      connector = session.get('connectorId', 'Неизвестно')
      time = session.get('startTime', '')
      kwh = session.get('totalKwh', 0)
  
      # Формируем текст: склеиваем параметры и энергию в один блок
      if anvil.users.get_user()['role'] == 'Admin':
        driver_email = session.get('user_email', 'Неизвестный аккаунт')
        info_text = f"⚡ Станция: {station} | Коннектор: {connector}\n👤 Водитель: {driver_email}\n📅 Начата: {time}\n🔋 Потреблено: {kwh} кВт·ч"
      else:
        info_text = f"⚡ Станция: {station} | Коннектор: {connector}\n📅 Начата: {time}\n🔋 Потреблено: {kwh} кВт·ч"
  
        # Создаем текстовый лейбл динамически
      lbl_info = Label(text=info_text, wrap_on_spaces=True)
      self.card_1.add_component(lbl_info)
  
      # Создаем кнопку СТОП динамически для каждой сессии
      # (Для админа сохраняем параметры прямо в кнопку через замыкание или атрибуты)
      btn_stop = Button(text="СТОП", role="secondary-color", align="center")
      btn_stop.tag.station_id = session['stationId']
      btn_stop.tag.trans_id = session['transactionId']
  
      # Привязываем функцию клика
      btn_stop.set_event_handler('click', self.dynamic_btn_stop_click)
      self.card_1.add_component(btn_stop)
  
      # Добавляем визуальный разделитель между сессиями (если их несколько у админа)
      self.card_1.add_component(Spacer(height=20))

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

  @handle("timer_1", "tick")
  def timer_1_tick(self, **event_args):
    """This method is called Every [interval] seconds. Does not trigger if [interval] is 0."""
    self.refresh_data()
