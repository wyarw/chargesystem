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
    
    # ИНИЦИАЛИЗАЦИЯ СЕМАФОРА: при старте система свободна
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


  def nav_repeating_panel_click(self, item, **event_args):
    self.load_content(item["key"])
    
  
  def load_content(self, key):
    # 1. ПРОВЕРКА СЕМАФОРА: Если ИС прямо сейчас загружает данные — ПОЛНОСТЬЮ ИГНОРИРУЕМ НОВЫЙ КЛИК
    if self.is_loading:
      return # Выходим из функции, не переключая экран и не нагружая СУБД
      
    # Включаем семафор (ИС занята)
    self.is_loading = True
    
    # 2. ЖЕСТКАЯ ОЧИСТКА КОНТЕЙНЕРА: стираем прошлый экран СРАЗУ на входе,
    # чтобы формы физически не могли наложиться друг на друга
    self.content_panel.clear()
    
    try:
      # Авто-выбор вкладки делаем ТОЛЬКО при старте приложения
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
        
        # Повторно очищаем контейнер, если внутри блока start произошел сбой
        self.content_panel.clear()
        
      # Маршрутизация по вкладкам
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
      # 3. БЛОК FINALLY ОТРАБОТАЕТ ВСЕГДА: Снимаем блокировку, когда форма ПОЛНОСТЬСТЬЮ отрисовалась
      self.is_loading = False


  def button_1_click(self, **event_args):
    anvil.users.logout()
    open_form('LogOutForm')

