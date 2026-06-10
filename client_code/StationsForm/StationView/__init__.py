from ._anvil_designer import StationViewTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class StationView(StationViewTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    if self.item['status1'] == "Подготовка":
      self.start_button.enabled = True
    if self.item['status2'] == "Подготовка":
      self.start_button_copy.enabled = True

  def start_button_click(self, **event_args):
    try:
      station_copy = dict(self.item)
      resp = anvil.server.call('start_session_for_station', station_copy['id'], 1)

      if resp:
        # 1. ИСПРАВЛЕНО: Бесшумное уведомление вместо навязчивого alert()
        Notification("Зарядка успешно началась! Перенаправление...", 
                     title="Статус сессии", 
                     style="success", 
                     timeout=2).show()

        # 2. ИСПРАВЛЕНО: Автоматический бесшовный переход на вкладку "Текущая сессия"
        main_homepage = get_open_form()
        if hasattr(main_homepage, 'load_content'):
          main_homepage.load_content("session")
      else:
        alert("Ошибка начала сессии. Станция отклонила запрос.")
    except Exception as e:
      alert(f"Не удалось начать зарядку: {e}")


  def start_button_copy_click(self, **event_args):
    try:
      station_copy = dict(self.item)
      resp = anvil.server.call('start_session_for_station', station_copy['id'], 2)

      if resp:
        # То же самое для второго коннектора
        Notification("Зарядка успешно началась! Перенаправление...", 
                     title="Статус сессии", 
                     style="success", 
                     timeout=2).show()

        main_homepage = get_open_form()
        if hasattr(main_homepage, 'load_content'):
          main_homepage.load_content("session")
      else:
        alert("Ошибка начала сессии. Станция отклонила запрос.")
    except Exception as e:
      alert(f"Не удалось начать зарядку: {e}")
