from ._anvil_designer import StatisticTemplate
from anvil import *
import anvil.server
import anvil.users
import anvil.tables as tables
import anvil.tables.query as q
from anvil.tables import app_tables


class Statistic(StatisticTemplate):
  def __init__(self, **properties):
    # Set Form properties and Data Bindings.
    self.init_components(**properties)
    try:
      stat = anvil.server.call('get_ststistic_for_current_user')
      numbers = [float(v['kwt']) for v in stat]
      total = sum(numbers)
      self.sum = str(total)
      self.label_1.text = "Статистика за этот месяц. Итого: " + self.sum + " кВт."
      self.repeating_panel_1.items = stat
    except Exception as e:
      alert(f"Ошибка загрузки истории: {e}")
    # Any code you write here will run before the form opens.
