from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server

class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_session()

  def refresh_session(self):
    try:
      # Запрашиваем активные транзакции бесшумно
      data_list = anvil.server.call_s('get_active_transactions')

      if not data_list:
        self.session_repeating_panel.items = []
        return

      if isinstance(data_list, dict):
        data_list = [data_list]

      # ИСПРАВЛЕНО: Просто отдаем массив таблице, без лишних опасных get()
      self.session_repeating_panel.items = data_list

    except Exception as e:
      print(f"Ошибка получения текущей сессии: {e}")
