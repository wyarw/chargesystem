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

    # 1. ИСПРАВЛЕНО: Включаем встроенный таймер на 2 секунды и вешаем обработчик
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

  # 2. ИСПРАВЛЕНО: Добавлен метод глобального сердцебиения
  def global_heartbeat_tick(self, **event_args):
    """Каждые 2 секунды проверяет активный компонент в панели и обновляет данные"""
    # Если мы прямо сейчас загружаем новый экран, пропускаем тик, чтобы не мешать
    if self.is_loading:
      return

    # Достаем список компонентов, лежащих внутри content_panel
    active_components = self.content_panel.get_components()

    if active_components:
      # Наша текущая открытая форма (всегда первая в списке)
      active_form = active_components[0]

      # Если открыта SessionForm — вызываем обновление сессии
      if hasattr(active_form, 'refresh_session'):
        active_form.refresh_session()

      # Если открыта StationsForm — вызываем её обновление (проверьте имя функции в StationsForm)
      elif hasattr(active_form, 'refresh_stations'):
        active_form.refresh_stations()

      # Если это админская панель станций — тоже дергаем обновление, если функция там есть
      elif hasattr(active_form, 'refresh_admin_stations'):
        active_form.refresh_admin_stations()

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
        self.content_panel.add_component(SessionForm(role=self.role))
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

    # ИСПРАВЛЕНО: Перед полным уходом из приложения тушим глобальный таймер, 
    # чтобы он не пытался опрашивать сервер из закрытого аккаунта
    self.timer_1.interval = 0

    from ..LogOutForm import LogOutForm
    open_form(LogOutForm())
