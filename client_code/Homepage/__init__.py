from ._anvil_designer import HomepageTemplate
from anvil import *
import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.users

class Homepage(HomepageTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)

    # Жестко запускаем глобальный таймер на 2 секунды для ВСЕХ
    self.timer_1.set_event_handler('tick', self.global_heartbeat_tick)
    self.timer_1.interval = 2

    self.is_loading = False

    user = anvil.users.get_user()
    while not user:
      user = anvil.users.login_with_form()

    self.role = user['role']
    self.username = user['email']
    items = [
      {"name": "Станции", "key": "stations"},
      {"name": "Текущая сессия", "key": "session"},
      {"name": "История", "key": "Statistic"},
    ]
    if self.role == "Admin":
      items.append({"name": "Админ: Пользователи", "key": "AdminUserForm"})
      items.append({"name": "Админ: Станции", "key": "AdminStationForm"})

    self.nav_repeating_panel.items = items
    self.user_label.text = f"Роль: {self.role}\nИмя: {self.username}"

    self.nav_repeating_panel.set_event_handler('x-click', self.nav_repeating_panel_click)

    if self.role == "Admin":
      self.load_content("AdminStationForm")
    else:
      self.load_content("start")

  def global_heartbeat_tick(self, **event_args):
    """Каждые 2 секунды бесшумно дергает функции автообновления на 3 главных вкладках"""
    if self.is_loading:
      return

    active_components = self.content_panel.get_components()

    if active_components:
      # ИСПРАВЛЕНО: Берем конкретную форму (первый элемент массива), а не сам массив!
      active_form = active_components[0]

      try:
        if hasattr(active_form, 'refresh_session'):
          active_form.refresh_session()

        elif hasattr(active_form, 'refresh_stations'):
          active_form.refresh_stations()

        elif hasattr(active_form, 'refresh_statistic'):
          active_form.refresh_statistic()

      except Exception as e:
        print(f"[HEARTBEAT ERROR] Ошибка автообновления подформы: {e}")


  def nav_repeating_panel_click(self, item, **event_args):
    self.load_content(item["key"])

  def load_content(self, key):
    if self.is_loading:
      return 

    self.is_loading = True
    self.content_panel.clear()

    try:
      if key == "start":
        try:
          active_sessions = anvil.server.call('get_active_transactions')
          if active_sessions:  
            key = "session"
          else: 
            key = "stations"
        except Exception as e:
          alert(f"Ошибка стартовой проверки сессий: {e}")
          key = "stations"

        self.content_panel.clear()

      if key == "stations":
        from ..StationsForm import StationsForm
        self.content_panel.add_component(StationsForm(role=self.role))
      elif key == "session":
        from ..SessionForm import SessionForm
        session_instance = SessionForm(role=self.role)
        self.content_panel.add_component(session_instance)
        # Форсируем бесшумный апдейт базы данных в момент открытия!
        session_instance.refresh_session()
      elif key == "Statistic":
        from ..Statistic import Statistic
        self.content_panel.add_component(Statistic(role=self.role))
      elif key == "AdminStationForm":
        from ..AdminStationForm import AdminStationForm
        self.content_panel.add_component(AdminStationForm(role=self.role))
      elif key == "AdminUserForm":
        from ..AdminUserForm import AdminUserForm
        self.content_panel.add_component(AdminUserForm(role=self.role))
      else:
        alert("Недоступный раздел")

    except Exception as e:
      alert(f"Ошибка монтирования интерфейсного компонента: {e}")
    finally:
      self.is_loading = False

  def button_1_click(self, **event_args):
    anvil.users.logout()
    self.timer_1.interval = 0 
    from ..LogOutForm import LogOutForm
    open_form(LogOutForm())

  @handle("timer_1", "tick")
  def timer_1_tick(self, **event_args):
    self.global_heartbeat_tick()
