from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server
import anvil.users

class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_session()

  def refresh_session(self):
    """Метод бесшумного периодического обновления экрана текущей сессии (каждые 2 секунды)"""
    try:
      data_list = anvil.server.call_s('get_active_transactions')
    except Exception as e:
      print(f"Ошибка вызова сервера: {e}")
      return

    # Извлекаем все динамические компоненты, которые сейчас лежат на панели
    current_components = self.linear_panel_1.get_components()

    # СЛУЧАЙ 1: Активных сессий нет
    if not data_list:
      # Если на экране до этого что-то было или панель пуста — перерисовываем один раз заглушку
      if not current_components or not isinstance(current_components[0], Label) or current_components[0].text != "У вас нет активных зарядных сессий в данный момент.":
        self.linear_panel_1.clear()
        lbl_empty = Label(text="У вас нет активных зарядных сессий в данный момент.", align="center")
        self.linear_panel_1.add_component(lbl_empty)
      return

    # СЛУЧАЙ 2: Количество сессий изменилось (началась новая зарядка или одна из нескольких завершилась)
    # Каждая сессия создает 2 компонента (Label + Button), поэтому проверяем длину массива
    if len(current_components) != len(data_list) * 2:
      self.linear_panel_1.clear()
      current_components = []

    # СЛУЧАЙ 3: Зарядка идет стабильно, плавно обновляем только текст внутри существующих лейблов
    for i, session in enumerate(data_list):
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

      # Если компоненты для этой итерации уже созданы на панели — просто обновляем текст (БЕЗ МЕРЦАНИЯ!)
      label_index = i * 2
      if label_index < len(current_components):
        current_components[label_index].text = info_text
      else:
        # Если это первый запуск или сброс панели — создаем элементы с нуля
        lbl_info = Label(text=info_text, align="center")
        self.linear_panel_1.add_component(lbl_info)

        btn_stop = Button(
          text="СТОП", 
          align="center", 
          background="theme:Error", 
          foreground="#ffffff"      
        )
        btn_stop.tag.station_id = station
        btn_stop.tag.trans_id = session['transactionId']
        btn_stop.set_event_handler('click', self.button_1_click)
        self.linear_panel_1.add_component(btn_stop)


  @handle("button_1", "click")
  def button_1_click(self, **event_args):
    """Универсальный обработчик клика по динамической кнопке СТОП, адаптированный под смартфоны"""
    sender = event_args.get('sender')
    if not sender:
      return

    station_id = sender.tag.station_id
    trans_id = sender.tag.trans_id

    main_homepage = get_open_form()
    if hasattr(main_homepage, 'timer_1'):
      main_homepage.timer_1.interval = 0

    user_confirmed = alert(
      text=f"Вы действительно хотите принудительно остановить текущую зарядную сессию?",
      title="Предупреждение об остановке",
      large=False,
      buttons=[("Да, остановить", True), ("Отмена", False)]
    )

    if hasattr(main_homepage, 'timer_1'):
      main_homepage.timer_1.interval = 2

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

