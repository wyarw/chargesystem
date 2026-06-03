from ._anvil_designer import HomepageTemplate
from anvil import *
import anvil.server
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables
import anvil.users


class Homepage(HomepageTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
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
    # Добавим динамические пункты
    if self.role == "Admin":
      items.append({"name": "Админ: Пользователи", "key": "AdminUserForm"})
      items.append({"name": "Админ: Станции", "key": "AdminStationForm"})
    #items.append({"name": "Профиль", "key": "profile"})
    self.nav_repeating_panel.items = items
    self.user_label.text = f"""
    Роль: {self.role}
    Имя: {self.username}"""
    
    # подписка на кастомное событие
    self.nav_repeating_panel.set_event_handler('x-click', self.nav_repeating_panel_click)
    if self.role == "Admin":
      self.load_content("AdminStationForm")
    else:
      self.load_content("start")


  def nav_repeating_panel_click(self, item, **event_args):
    self.load_content(item["key"])
    
  
  def load_content(self, key):
    if key == "start" or key == "session" or key == "stations":
      try:
        data = anvil.server.call('get_active_trunsaction')
        if data:
          key ="session"
        else: 
          key ="stations"
      except Exception as e:
        alert(f"Ошибка получения текущей сессии: {e}")
      
    if key == "stations":
      from ..StationsForm import StationsForm
      self.content_panel.clear()
      self.content_panel.add_component(StationsForm(role=self.role))
    elif key == "session":
      from ..SessionForm import SessionForm
      self.content_panel.clear()
      self.content_panel.add_component(SessionForm(role=self.role))
    elif key == "Statistic":
      from ..Statistic import Statistic
      self.content_panel.clear()
      self.content_panel.add_component(Statistic(role=self.role))
    elif key == "AdminStationForm":
      from ..AdminStationForm import AdminStationForm
      self.content_panel.clear()
      self.content_panel.add_component(AdminStationForm(role=self.role))
    elif key == "AdminUserForm":
      from ..AdminUserForm import AdminUserForm
      self.content_panel.clear()
      self.content_panel.add_component(AdminUserForm(role=self.role))
    else:
      alert("Недоступный раздел")


  def button_1_click(self, **event_args):
    anvil.users.logout()
    open_form('LogOutForm')
    pass
