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

      # Получаем список уже отрисованных строк на экране
      current_rows = self.session_repeating_panel.get_components()

      # ИСПРАВЛЕНО: Если количество сессий совпадает, просто обновляем данные внутри строк без их перерисовки!
      if len(current_rows) == len(data_list):
        for idx, row_component in enumerate(current_rows):
          # Передаем обновленный словарь данных в компонент строки
          row_component.update_data(data_list[idx])
      else:
        # Если сессия только что началась или завершилась (количество изменилось) — перерисовываем один раз
        self.session_repeating_panel.items = data_list

    except Exception as e:
      print(f"Ошибка получения текущей сессии: {e}")
