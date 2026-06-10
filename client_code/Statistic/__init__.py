from ._anvil_designer import StatisticTemplate
from anvil import *
import anvil.server
import anvil.users

class Statistic(StatisticTemplate):
  def __init__(self, **properties):
    self.init_components(**properties)
    self.refresh_statistic()

  def refresh_statistic(self):
    try:
      stat = anvil.server.call_s('get_statistic_for_current_user')

      numbers = [float(v['kwt']) for v in stat]
      total = sum(numbers)
      self.sum = f"{total:.2f}" 
      self.label_1.text = f"Статистика за этот месяц. Итого: {self.sum} кВт."

      current_user = anvil.users.get_user()
      is_admin = current_user and current_user['role'] == 'Admin'

      if is_admin:
        self.data_grid_admin.visible = True
        self.data_grid_user.visible = False

        self.repeating_panel_1.items = stat
      else:
        self.data_grid_admin.visible = False
        self.data_grid_user.visible = True

        self.repeating_panel_2.items = stat

    except Exception as e:
      alert(f"Ошибка загрузки истории: {e}")
