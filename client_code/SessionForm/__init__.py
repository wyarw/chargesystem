from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server
import anvil.users

class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_session() # Изменено имя метода

  def refresh_session(self): # ИСПРАВЛЕНО: Имя метода теперь совпадает с глобальным таймером Homepage
    """Метод периодического обновления экрана текущей сессии (вызывается из Homepage каждые 2 секунды)"""
    try:
      data_list = anvil.server.call_s('get_active_transactions')
    except Exception as e:
      print(f"Ошибка вызова сервера: {e}")
      return

    # Очищаем только внутреннюю панель, сохраняя DOM-модель таймеров
    self.linear_panel_1.clear()

    if not data_list:
      lbl_empty = Label(text="У вас нет активных зарядных сессий в данный момент.", align="center")
      self.linear_panel_1.add_component(lbl_empty)
      return

    for session in data_list:
      station = session.get('stationId', 'Неизвестно')
      connector = session.get('connectorId', 'Неизвестно')
      time = session.get('startTime', '')
      kwh = session.get('totalKwh', 0)

      current_user = anvil.users.get_user()
      if current_user and current_user['role'] == 'Admin':
        driver_email = session.get('user_email', 'Неизвестный аккаунт')
        info_text = f"⚡ Станция: {station} | Коннектор: {connector}\n👤 Водитель: {driver_email}\n📅 Начата: {time}\n🔋 Потреблено: {kwh} кВт·ч"
      else:
        info_text = f"⚡ Станция: {station} | Коннектор: {connector}\n📅 Начата: {time}\n🔋 Потреблено: {kwh} кВт·ч"

      # ИСПРАВЛЕНО: Явное центрирование текста киловатт на панели
      lbl_info = Label(text=info_text, align="center")
      self.linear_panel_1.add_component(lbl_info)

      # Красная кнопка из темы без лишнего кода
      btn_stop = Button(
        text="СТОП", 
        align="center", 
        background="theme:Error", 
        foreground="#ffffff"      
      )

      btn_stop.tag.station_id = session['stationId']
      btn_stop.tag.trans_id = session['transactionId']

      btn_stop.set_event_handler('click', self.button_1_click)
      self.linear_panel_1.add_component(btn_stop)

      self.linear_panel_1.add_component(Spacer(height=25))

  # Локальный таймер в SessionForm больше не нужен и его можно выключить (interval=0),
  # так как Homepage теперь сам будет обновлять этот экран каждые 2 секунды через refresh_session!

  def button_1_click(self, **event_args):
    """Универсальный обработчик клика по динамической кнопке СТОП"""
    sender = event_args.get('sender')
    if not sender:
      return

    station_id = sender.tag.station_id
    trans_id = sender.tag.trans_id

    user_confirmed = confirm(
      text=f"Вы действительно хотите принудительно остановить текущую зарядную сессию?",
      title="Предупреждение об остановке",
      large=False,
      buttons=[("Да, остановить", True), ("Отмена", False)]
    )

    if not user_confirmed:
      return 

    sender.text = "...Стоп"
    sender.enabled = False

    try:
      success = anvil.server.call('stop_session_for_station', station_id, trans_id)
      if success:
        Notification("Зарядная сессия успешно завершена", title="Успех", style="success").show()
        self.refresh_session() 
      else:
        alert("Не удалось остановить сессию. Проверьте статус подключения зарядной станции.")
    except Exception as e:
      alert(f"Ошибка связи с сервером: {e}")
    finally:
      sender.text = "СТОП"
      sender.enabled = True
