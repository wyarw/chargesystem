from ._anvil_designer import SessionFormTemplate
from anvil import *
import anvil.server

class SessionForm(SessionFormTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_session()

  def refresh_session(self):
    try:
      data_list = anvil.server.call_s('get_active_transactions')

      if not data_list:
        self.session_repeating_panel.items = []
        return

      if isinstance(data_list, dict):
        data_list = [data_list]

      # Получаем список уже отрисованных строк на экране
      current_rows = self.session_repeating_panel.get_components()

      # Если количество сессий на экране совпадает с сервером — точечно обновляем кВт
      if len(current_rows) == len(data_list):
        for idx, row_component in enumerate(current_rows):
          fresh_kwh = data_list[idx].get('totalKwh', 0)
          # Вызываем точечный апдейт киловатт
          row_component.update_kwh(fresh_kwh)
      else:
        # Перерисовываем список с нуля только если сессия только что началась или закрылась
        self.session_repeating_panel.items = data_list

    except Exception as e:
      print(f"Ошибка получения текущей сессии: {e}")
