from ._anvil_designer import StatisticTemplate
from anvil import *
import anvil.server
import anvil.users

class Statistic(StatisticTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    # При открытии вкладки сразу загружаем данные первый раз
    self.refresh_statistic()

  def refresh_statistic(self):
    try:
      stat = anvil.server.call_s('get_statistic_for_current_user')

      numbers = [float(v['kwt']) for v in stat]
      total = sum(numbers)
      self.sum = f"{total:.2f}" 
      self.label_1.text = f"Статистика за этот месяц. Итого: {self.sum} кВт."

      self.repeating_panel_1.items = stat

    except Exception as e:
      alert(f"Ошибка загрузки истории: {e}")
